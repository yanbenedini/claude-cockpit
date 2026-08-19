"""Escrita destrutiva sobre transcripts, com rede de seguranca.

Um transcript e o historico real de uma conversa e a base do ``claude --resume``.
Por isso nada aqui apaga direto:

* excluir sessao move o arquivo para a lixeira; a remocao definitiva e um segundo
  passo explicito;
* excluir task grava antes uma copia integral do transcript na lixeira e so
  depois reescreve o arquivo sem as linhas daquela task.

Reescrever o meio de um transcript rompe a cadeia ``parentUuid``: a sessao
continua legivel pelo dashboard, mas ``claude --resume`` naquela sessao pode nao
funcionar. Quem chama precisa avisar o usuario.
"""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import structlog

from claude_cockpit.domain.entities import Account, TrashedItem
from claude_cockpit.infrastructure.account_probe import PROJECTS_DIRNAME
from claude_cockpit.infrastructure.transcript_reader import is_user_prompt

logger = structlog.get_logger(__name__)

METADATA_SUFFIX = ".meta.json"
TRANSCRIPT_SUFFIX = ".jsonl"


class DeleteNotAllowedError(Exception):
    """Escrita desabilitada na configuracao."""


class TranscriptNotFoundError(Exception):
    """Transcript inexistente."""


class TaskNotFoundError(Exception):
    """Indice de task fora do intervalo da sessao."""


class TrashItemNotFoundError(Exception):
    """Item inexistente na lixeira."""


class TrashWriteError(Exception):
    """Falha ao escrever no diretorio de dados ou na lixeira."""


@dataclass(frozen=True, slots=True)
class DeleteOutcome:
    """Resultado de uma exclusao."""

    session_id: str
    bytes_freed: int
    moved_to_trash: bool
    trash_id: str | None
    resume_broken: bool = False
    removed_lines: int = 0


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _stamp() -> str:
    return _now().strftime("%Y%m%dT%H%M%S%f")


class FileSystemTranscriptWriter:
    """Aplica exclusoes no sistema de arquivos."""

    def __init__(self, trash_dir: Path, *, allow_delete: bool) -> None:
        self._trash_dir = trash_dir
        self._allow_delete = allow_delete

    # -- consultas ---------------------------------------------------------
    @property
    def allow_delete(self) -> bool:
        return self._allow_delete

    def list_trash(self) -> list[TrashedItem]:
        if not self._trash_dir.is_dir():
            return []
        items: list[TrashedItem] = []
        for meta_file in sorted(self._trash_dir.glob(f"*{METADATA_SUFFIX}")):
            item = self._read_metadata(meta_file)
            if item is not None:
                items.append(item)
        items.sort(key=lambda entry: entry.deleted_at, reverse=True)
        return items

    def trash_size_bytes(self) -> int:
        return sum(item.size_bytes for item in self.list_trash())

    # -- exclusoes ---------------------------------------------------------
    def delete_session(
        self,
        account: Account,
        session_id: str,
        *,
        hard: bool = False,
    ) -> DeleteOutcome:
        self._require_permission()
        path = self._locate(account, session_id)
        size = path.stat().st_size

        if hard:
            self._unlink(path)
            logger.info("session_deleted", session_id=session_id, hard=True, bytes=size)
            return DeleteOutcome(
                session_id=session_id, bytes_freed=size, moved_to_trash=False, trash_id=None
            )

        trash_id = self._move_to_trash(account, path, session_id, reason="session_deleted")
        logger.info("session_trashed", session_id=session_id, trash_id=trash_id, bytes=size)
        return DeleteOutcome(
            session_id=session_id, bytes_freed=size, moved_to_trash=True, trash_id=trash_id
        )

    def delete_task(self, account: Account, session_id: str, task_index: int) -> DeleteOutcome:
        """Remove as linhas de uma task, guardando backup integral antes."""
        self._require_permission()
        path = self._locate(account, session_id)
        original_size = path.stat().st_size

        lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
        start, end = self._task_bounds(lines, task_index)

        trash_id = self._copy_to_trash(account, path, session_id, reason="task_deleted")
        remaining = lines[:start] + lines[end:]
        self._atomic_write(path, remaining)

        freed = original_size - path.stat().st_size
        removed = end - start
        logger.info(
            "task_deleted",
            session_id=session_id,
            task_index=task_index,
            removed_lines=removed,
            bytes=freed,
        )
        return DeleteOutcome(
            session_id=session_id,
            bytes_freed=freed,
            moved_to_trash=False,
            trash_id=trash_id,
            resume_broken=True,
            removed_lines=removed,
        )

    # -- lixeira -----------------------------------------------------------
    def restore(self, trash_id: str) -> TrashedItem:
        self._require_permission()
        meta_file = self._trash_dir / f"{trash_id}{METADATA_SUFFIX}"
        item = self._read_metadata(meta_file)
        if item is None:
            raise TrashItemNotFoundError(trash_id)

        payload = self._trash_dir / f"{trash_id}{TRANSCRIPT_SUFFIX}"
        if not payload.is_file():
            raise TrashItemNotFoundError(trash_id)

        target = Path(item.original_path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(payload), str(target))
        except OSError as error:
            raise TrashWriteError(str(error)) from error
        meta_file.unlink(missing_ok=True)
        logger.info("session_restored", session_id=item.session_id, trash_id=trash_id)
        return item

    def purge(self, trash_id: str | None = None) -> int:
        """Apaga um item da lixeira, ou toda ela. Devolve os bytes liberados."""
        self._require_permission()
        targets = (
            [item for item in self.list_trash() if item.trash_id == trash_id]
            if trash_id
            else self.list_trash()
        )
        if trash_id and not targets:
            raise TrashItemNotFoundError(trash_id)

        freed = 0
        for item in targets:
            payload = self._trash_dir / f"{item.trash_id}{TRANSCRIPT_SUFFIX}"
            meta = self._trash_dir / f"{item.trash_id}{METADATA_SUFFIX}"
            if payload.is_file():
                freed += payload.stat().st_size
                self._unlink(payload)
            meta.unlink(missing_ok=True)
        logger.info("trash_purged", items=len(targets), bytes=freed)
        return freed

    # -- internos ----------------------------------------------------------
    def _require_permission(self) -> None:
        if not self._allow_delete:
            raise DeleteNotAllowedError("delete disabled")

    def _locate(self, account: Account, session_id: str) -> Path:
        if "/" in session_id or "\\" in session_id or session_id in {"..", "."}:
            raise TranscriptNotFoundError(session_id)
        root = Path(account.data_dir).expanduser() / PROJECTS_DIRNAME
        for candidate in root.glob(f"*/{session_id}{TRANSCRIPT_SUFFIX}"):
            resolved = candidate.resolve()
            if root.resolve() not in resolved.parents:
                continue
            return resolved
        raise TranscriptNotFoundError(session_id)

    @staticmethod
    def _task_bounds(lines: list[str], task_index: int) -> tuple[int, int]:
        """Intervalo [inicio, fim) das linhas da task (1-based)."""
        starts: list[int] = []
        for number, raw in enumerate(lines):
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                entry = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict) and is_user_prompt(entry):
                starts.append(number)

        if task_index < 1 or task_index > len(starts):
            raise TaskNotFoundError(str(task_index))
        start = starts[task_index - 1]
        end = starts[task_index] if task_index < len(starts) else len(lines)
        return start, end

    def _move_to_trash(self, account: Account, path: Path, session_id: str, *, reason: str) -> str:
        trash_id = self._prepare_trash_id(session_id)
        self._write_metadata(trash_id, account, path, session_id, reason)
        try:
            shutil.move(str(path), str(self._trash_dir / f"{trash_id}{TRANSCRIPT_SUFFIX}"))
        except OSError as error:
            (self._trash_dir / f"{trash_id}{METADATA_SUFFIX}").unlink(missing_ok=True)
            raise TrashWriteError(str(error)) from error
        return trash_id

    def _copy_to_trash(self, account: Account, path: Path, session_id: str, *, reason: str) -> str:
        trash_id = self._prepare_trash_id(session_id)
        self._write_metadata(trash_id, account, path, session_id, reason)
        try:
            shutil.copy2(str(path), str(self._trash_dir / f"{trash_id}{TRANSCRIPT_SUFFIX}"))
        except OSError as error:
            (self._trash_dir / f"{trash_id}{METADATA_SUFFIX}").unlink(missing_ok=True)
            raise TrashWriteError(str(error)) from error
        return trash_id

    def _prepare_trash_id(self, session_id: str) -> str:
        try:
            self._trash_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise TrashWriteError(str(error)) from error
        return f"{_stamp()}-{session_id}"

    def _write_metadata(
        self,
        trash_id: str,
        account: Account,
        path: Path,
        session_id: str,
        reason: str,
    ) -> None:
        payload = {
            "trash_id": trash_id,
            "session_id": session_id,
            "project_slug": path.parent.name,
            "account_id": account.id,
            "reason": reason,
            "size_bytes": path.stat().st_size,
            "deleted_at": _now().isoformat(),
            "original_path": str(path),
        }
        meta = self._trash_dir / f"{trash_id}{METADATA_SUFFIX}"
        try:
            with meta.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
        except OSError as error:
            raise TrashWriteError(str(error)) from error

    @staticmethod
    def _read_metadata(meta_file: Path) -> TrashedItem | None:
        try:
            with meta_file.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(data, dict):
            return None
        try:
            return TrashedItem(
                trash_id=str(data["trash_id"]),
                session_id=str(data["session_id"]),
                project_slug=str(data.get("project_slug", "")),
                account_id=str(data.get("account_id", "")),
                reason=str(data.get("reason", "")),
                size_bytes=int(data.get("size_bytes", 0)),
                deleted_at=datetime.fromisoformat(str(data["deleted_at"])),
                original_path=str(data["original_path"]),
            )
        except (KeyError, ValueError):
            return None

    @staticmethod
    def _unlink(path: Path) -> None:
        try:
            path.unlink()
        except OSError as error:
            raise TrashWriteError(str(error)) from error

    @staticmethod
    def _atomic_write(path: Path, lines: list[str]) -> None:
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                handle.writelines(lines)
                handle.flush()
                os.fsync(handle.fileno())
            temporary.replace(path)
        except OSError as error:
            temporary.unlink(missing_ok=True)
            raise TrashWriteError(str(error)) from error
