"""Leitura dos transcripts JSONL do Claude Code.

O transcript e a fonte de verdade do uso. Duas armadilhas ja medidas em dados
reais moldam este parser:

1. A mesma resposta de API aparece varias vezes no arquivo (uma linha por bloco
   de conteudo). Sem deduplicar por ``requestId`` o total infla -- 81 linhas de
   usage correspondiam a 45 respostas reais.
2. ``type: "user"`` cobre tanto prompts reais quanto resultados de ferramenta.
   Prompt real tem ``content`` string; resultado de ferramenta tem lista de
   blocos ``tool_result``. Usar a distincao errada quebra a contagem por task.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

import structlog

from claude_cockpit.domain import pricing
from claude_cockpit.domain.entities import (
    ApiCall,
    ContextPoint,
    Session,
    Task,
    TokenUsage,
)
from claude_cockpit.types import JsonObject

logger = structlog.get_logger(__name__)

PROMPT_PREVIEW_LIMIT = 160
_COMMAND_PREFIXES = ("<command-", "<local-command-")


def _parse_timestamp(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _as_int(value: object) -> int:
    return value if isinstance(value, int) else 0


def is_user_prompt(entry: JsonObject) -> bool:
    """Identifica um prompt real do usuario, que abre uma nova task."""
    if entry.get("type") != "user":
        return False
    if entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
        return False
    message = entry.get("message")
    if not isinstance(message, dict):
        return False
    content = message.get("content")
    if not isinstance(content, str):
        return False
    head = content.lstrip()
    return not head.startswith(_COMMAND_PREFIXES)


def _usage_from(raw: JsonObject) -> TokenUsage:
    creation = raw.get("cache_creation")
    write_5m = 0
    write_1h = 0
    if isinstance(creation, dict):
        write_5m = _as_int(creation.get("ephemeral_5m_input_tokens"))
        write_1h = _as_int(creation.get("ephemeral_1h_input_tokens"))
    declared_write = _as_int(raw.get("cache_creation_input_tokens"))
    if write_5m + write_1h != declared_write:
        # Sem a decomposicao confiavel, trata tudo como TTL de 5 minutos.
        write_5m, write_1h = declared_write, 0

    details = raw.get("output_tokens_details")
    thinking = 0
    if isinstance(details, dict):
        thinking = _as_int(details.get("thinking_tokens"))

    return TokenUsage(
        input_tokens=_as_int(raw.get("input_tokens")),
        output_tokens=_as_int(raw.get("output_tokens")),
        cache_write_5m_tokens=write_5m,
        cache_write_1h_tokens=write_1h,
        cache_read_tokens=_as_int(raw.get("cache_read_input_tokens")),
        thinking_tokens=thinking,
    )


def _tools_from(message: JsonObject) -> tuple[str, ...]:
    content = message.get("content")
    if not isinstance(content, list):
        return ()
    names: list[str] = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            name = block.get("name")
            if isinstance(name, str):
                names.append(name)
    return tuple(names)


def iter_entries(path: Path) -> Iterator[JsonObject]:
    """Percorre as linhas do transcript ignorando linhas corrompidas."""
    for entry, _ in iter_entries_with_size(path):
        yield entry


def iter_entries_with_size(path: Path) -> Iterator[tuple[JsonObject, int]]:
    """Como ``iter_entries``, mas informa quantos bytes a linha ocupa em disco."""
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            size = len(line.encode("utf-8"))
            stripped = line.strip()
            if not stripped:
                continue
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                yield parsed, size


def decode_project_slug(slug: str) -> str:
    """Converte o nome de pasta do Claude Code de volta para um caminho."""
    if not slug.startswith("-"):
        return slug
    return "/" + slug[1:].replace("-", "/")


class TranscriptParser:
    """Transforma um arquivo de transcript em uma ``Session``."""

    def __init__(self, *, reference_date: date | None = None) -> None:
        self._reference = reference_date or datetime.now().date()

    def parse(self, path: Path, project_slug: str) -> Session | None:
        session = Session(
            session_id=path.stem,
            project_slug=project_slug,
            project_path=decode_project_slug(project_slug),
        )
        seen_requests: set[str] = set()
        current_task: Task | None = None
        call_index = 0
        saw_any_entry = False

        for entry, line_size in iter_entries_with_size(path):
            saw_any_entry = True
            entry_type = entry.get("type")
            # Todas as linhas do bloco contam para a task corrente, igual ao que
            # a exclusao de task remove do arquivo.
            if current_task is not None:
                current_task.size_bytes += line_size

            if entry_type == "ai-title":
                title = entry.get("aiTitle")
                if isinstance(title, str) and title:
                    session.title = title
                continue

            if entry_type == "system" and entry.get("subtype") == "turn_duration":
                duration = _as_int(entry.get("durationMs"))
                session.total_turn_duration_ms += duration
                if current_task is not None:
                    current_task.duration_ms += duration
                continue

            self._absorb_context_fields(session, entry)

            if is_user_prompt(entry):
                if current_task is not None:
                    current_task.size_bytes -= line_size
                current_task = self._open_task(session, entry)
                current_task.size_bytes += line_size
                continue

            call = self._read_api_call(entry, seen_requests)
            if call is None:
                continue

            call_index += 1
            self._apply_call(session, current_task, call, call_index)

        # Sessao sem nenhuma resposta de API (aberta e interrompida) continua
        # valendo: ocupa espaco em disco e aparece no `claude --resume`. So um
        # arquivo sem nenhuma linha valida e descartado.
        if not saw_any_entry:
            return None
        return session

    def _absorb_context_fields(self, session: Session, entry: JsonObject) -> None:
        branch = entry.get("gitBranch")
        if isinstance(branch, str) and branch:
            session.git_branches.add(branch)
        version = entry.get("version")
        if isinstance(version, str) and version:
            session.cli_versions.add(version)

        cwd = entry.get("cwd")
        if not isinstance(cwd, str) or not cwd:
            return
        if cwd not in session.working_dirs:
            session.working_dirs.append(cwd)
        # O projeto e o diretorio onde a sessao comecou -- e o que nomeia a pasta
        # em ``projects/`` e o que ``claude --resume`` usa para agrupar. Usar o
        # ultimo cwd jogaria a sessao em outro grupo assim que houvesse um cd.
        if len(session.working_dirs) == 1:
            session.project_path = cwd

    def _open_task(self, session: Session, entry: JsonObject) -> Task:
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else ""
        preview = content.strip() if isinstance(content, str) else ""
        if len(preview) > PROMPT_PREVIEW_LIMIT:
            preview = preview[:PROMPT_PREVIEW_LIMIT].rstrip() + "..."

        timestamp = _parse_timestamp(entry.get("timestamp"))
        task = Task(
            index=len(session.tasks) + 1,
            prompt_preview=preview,
            started_at=timestamp,
        )
        session.tasks.append(task)
        session.user_prompts += 1
        self._touch_period(session, timestamp)
        return task

    def _read_api_call(self, entry: JsonObject, seen: set[str]) -> ApiCall | None:
        if entry.get("type") != "assistant":
            return None
        message = entry.get("message")
        if not isinstance(message, dict):
            return None
        raw_usage = message.get("usage")
        if not isinstance(raw_usage, dict):
            return None
        request_id = entry.get("requestId")
        if not isinstance(request_id, str) or not request_id or request_id in seen:
            return None
        seen.add(request_id)

        usage = _usage_from(raw_usage)
        model = message.get("model") if isinstance(message.get("model"), str) else None
        _, known = pricing.resolve(model)
        cost = pricing.estimate_cost(
            model_id=model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_write_5m_tokens=usage.cache_write_5m_tokens,
            cache_write_1h_tokens=usage.cache_write_1h_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            reference=self._reference,
        )
        effort = entry.get("effort")
        stop_reason = message.get("stop_reason")
        return ApiCall(
            request_id=request_id,
            timestamp=_parse_timestamp(entry.get("timestamp")),
            model=model,
            usage=usage,
            cost=cost,
            effort=effort if isinstance(effort, str) else None,
            is_sidechain=bool(entry.get("isSidechain")),
            pricing_known=known,
            tools_used=_tools_from(message),
            stop_reason=stop_reason if isinstance(stop_reason, str) else None,
        )

    def _apply_call(
        self,
        session: Session,
        task: Task | None,
        call: ApiCall,
        call_index: int,
    ) -> None:
        session.usage = session.usage.merge(call.usage)
        session.cost = session.cost.merge(call.cost)
        session.api_calls += 1
        if call.is_sidechain:
            session.sidechain_calls += 1

        session.full_price_usd += pricing.full_price_cost(
            model_id=call.model,
            total_input_tokens=call.usage.total_input_tokens,
            output_tokens=call.usage.output_tokens,
            reference=self._reference,
        )

        if call.model:
            session.models_used[call.model] = session.models_used.get(call.model, 0) + 1
            window = pricing.context_window_for(call.model)
            session.context_window = max(session.context_window, window)
        if not call.pricing_known and call.model:
            session.unknown_pricing_models.add(call.model)
        if call.effort:
            session.efforts_used[call.effort] = session.efforts_used.get(call.effort, 0) + 1

        for tool in call.tools_used:
            session.tools_used[tool] = session.tools_used.get(tool, 0) + 1
            if task is not None:
                task.tools_used[tool] = task.tools_used.get(tool, 0) + 1

        context_tokens = call.usage.total_input_tokens
        session.peak_context_tokens = max(session.peak_context_tokens, context_tokens)
        window = pricing.context_window_for(call.model)
        session.context_timeline.append(
            ContextPoint(
                timestamp=call.timestamp,
                call_index=call_index,
                context_tokens=context_tokens,
                context_percent=min(100.0, context_tokens / window * 100) if window else 0.0,
                new_tokens=call.usage.new_tokens,
                model=call.model,
            )
        )

        self._touch_period(session, call.timestamp)

        if task is not None:
            task.usage = task.usage.merge(call.usage)
            task.cost = task.cost.merge(call.cost)
            task.api_calls += 1
            task.ended_at = call.timestamp or task.ended_at
            if call.model:
                task.models_used[call.model] = task.models_used.get(call.model, 0) + 1

    @staticmethod
    def _touch_period(session: Session, moment: datetime | None) -> None:
        if moment is None:
            return
        if session.started_at is None or moment < session.started_at:
            session.started_at = moment
        if session.ended_at is None or moment > session.ended_at:
            session.ended_at = moment
