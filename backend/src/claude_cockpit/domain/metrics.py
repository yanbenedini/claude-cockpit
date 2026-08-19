"""Agregacoes puras sobre as sessoes de uma conta.

Nenhuma funcao aqui conhece HTTP, arquivos ou frameworks -- recebem sessoes e
devolvem estruturas prontas para a borda serializar.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from claude_cockpit.domain.entities import Session, TokenUsage
from claude_cockpit.domain.pricing import CostBreakdown

# Transcripts guardam timestamps em UTC. Todo bucket por dia/dia-da-semana/hora
# converte para este fuso antes de agrupar, senao "hoje" e "agora" no heatmap
# ficam com a hora do UTC em vez da hora real de quem usou o Claude Code.
LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


@dataclass(frozen=True, slots=True)
class DailyPoint:
    """Consumo agregado de um dia."""

    day: date
    new_tokens: int
    cache_read_tokens: int
    cost_usd: float
    api_calls: int
    sessions: int
    tasks: int


@dataclass(frozen=True, slots=True)
class ModelStat:
    model: str
    api_calls: int
    new_tokens: int
    output_tokens: int
    cost_usd: float


@dataclass(frozen=True, slots=True)
class ProjectStat:
    project_path: str
    sessions: int
    new_tokens: int
    cost_usd: float
    api_calls: int
    last_activity: datetime | None


@dataclass(frozen=True, slots=True)
class ToolStat:
    tool: str
    calls: int


@dataclass(frozen=True, slots=True)
class HeatmapCell:
    """Celula do mapa de atividade: dia da semana x hora."""

    weekday: int
    hour: int
    api_calls: int
    new_tokens: int


@dataclass(frozen=True, slots=True)
class SessionSummary:
    """Resumo de sessao usado nas listagens."""

    session_id: str
    title: str | None
    project_path: str
    size_bytes: int
    started_at: datetime | None
    ended_at: datetime | None
    duration_seconds: float
    new_tokens: int
    cache_read_tokens: int
    processed_tokens: int
    cost_usd: float
    cache_savings_usd: float
    api_calls: int
    tasks: int
    peak_context_tokens: int
    peak_context_percent: float
    context_window: int
    models: list[str]
    top_tools: list[ToolStat]
    git_branches: list[str]
    has_unknown_pricing: bool


@dataclass(slots=True)
class AccountOverview:
    """Painel consolidado de uma conta."""

    account_id: str
    usage: TokenUsage = field(default_factory=TokenUsage)
    cost: CostBreakdown = field(default_factory=CostBreakdown)
    full_price_usd: float = 0.0
    cache_savings_usd: float = 0.0
    sessions: int = 0
    api_calls: int = 0
    tasks: int = 0
    projects: int = 0
    active_days: int = 0
    first_activity: datetime | None = None
    last_activity: datetime | None = None
    total_duration_seconds: float = 0.0
    daily: list[DailyPoint] = field(default_factory=list)
    by_model: list[ModelStat] = field(default_factory=list)
    by_project: list[ProjectStat] = field(default_factory=list)
    by_tool: list[ToolStat] = field(default_factory=list)
    by_effort: list[ToolStat] = field(default_factory=list)
    heatmap: list[HeatmapCell] = field(default_factory=list)
    top_sessions: list[SessionSummary] = field(default_factory=list)
    unknown_pricing_models: list[str] = field(default_factory=list)

    @property
    def avg_tokens_per_task(self) -> float:
        return self.usage.new_tokens / self.tasks if self.tasks else 0.0

    @property
    def avg_tokens_per_session(self) -> float:
        return self.usage.new_tokens / self.sessions if self.sessions else 0.0

    @property
    def avg_cost_per_task(self) -> float:
        return self.cost.total_usd / self.tasks if self.tasks else 0.0

    @property
    def cache_read_ratio(self) -> float:
        """Fracao do prompt total que veio do cache."""
        total = self.usage.total_input_tokens
        return self.usage.cache_read_tokens / total if total else 0.0


def top_tools(counter: dict[str, int], limit: int = 5) -> list[ToolStat]:
    ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    return [ToolStat(tool=name, calls=count) for name, count in ordered[:limit]]


def summarize_session(session: Session) -> SessionSummary:
    return SessionSummary(
        session_id=session.session_id,
        title=session.title,
        project_path=session.project_path,
        size_bytes=session.size_bytes,
        started_at=session.started_at,
        ended_at=session.ended_at,
        duration_seconds=session.duration_seconds,
        new_tokens=session.usage.new_tokens,
        cache_read_tokens=session.usage.cache_read_tokens,
        processed_tokens=session.usage.processed_tokens,
        cost_usd=session.cost.total_usd,
        cache_savings_usd=session.cache_savings_usd,
        api_calls=session.api_calls,
        tasks=len([task for task in session.tasks if task.api_calls]),
        peak_context_tokens=session.peak_context_tokens,
        peak_context_percent=session.peak_context_percent,
        context_window=session.context_window,
        models=sorted(session.models_used),
        top_tools=top_tools(session.tools_used),
        git_branches=sorted(session.git_branches),
        has_unknown_pricing=bool(session.unknown_pricing_models),
    )


def build_overview(account_id: str, sessions: list[Session]) -> AccountOverview:
    """Consolida todas as sessoes de uma conta em um unico painel."""
    overview = AccountOverview(account_id=account_id)
    if not sessions:
        return overview

    daily_calls: dict[date, int] = defaultdict(int)
    daily_new: dict[date, int] = defaultdict(int)
    daily_cache: dict[date, int] = defaultdict(int)
    daily_cost: dict[date, float] = defaultdict(float)
    daily_sessions: dict[date, set[str]] = defaultdict(set)
    daily_tasks: dict[date, int] = defaultdict(int)

    model_calls: dict[str, int] = defaultdict(int)
    model_new: dict[str, int] = defaultdict(int)
    model_out: dict[str, int] = defaultdict(int)
    model_cost: dict[str, float] = defaultdict(float)

    project_sessions: dict[str, int] = defaultdict(int)
    project_new: dict[str, int] = defaultdict(int)
    project_cost: dict[str, float] = defaultdict(float)
    project_calls: dict[str, int] = defaultdict(int)
    project_last: dict[str, datetime | None] = {}

    tool_calls: dict[str, int] = defaultdict(int)
    effort_calls: dict[str, int] = defaultdict(int)
    heat_calls: dict[tuple[int, int], int] = defaultdict(int)
    heat_tokens: dict[tuple[int, int], int] = defaultdict(int)
    unknown_models: set[str] = set()

    for session in sessions:
        overview.usage = overview.usage.merge(session.usage)
        overview.cost = overview.cost.merge(session.cost)
        overview.full_price_usd += session.full_price_usd
        overview.sessions += 1
        overview.api_calls += session.api_calls
        overview.tasks += len([task for task in session.tasks if task.api_calls])
        overview.total_duration_seconds += session.duration_seconds
        unknown_models |= session.unknown_pricing_models

        overview.first_activity = _min_moment(overview.first_activity, session.started_at)
        overview.last_activity = _max_moment(overview.last_activity, session.ended_at)

        project = session.project_path
        project_sessions[project] += 1
        project_new[project] += session.usage.new_tokens
        project_cost[project] += session.cost.total_usd
        project_calls[project] += session.api_calls
        project_last[project] = _max_moment(project_last.get(project), session.ended_at)

        for tool, count in session.tools_used.items():
            tool_calls[tool] += count
        for effort, count in session.efforts_used.items():
            effort_calls[effort] += count

        for point in session.context_timeline:
            if point.model:
                model_calls[point.model] += 1
                model_new[point.model] += point.new_tokens
            if point.timestamp is None:
                continue
            local = point.timestamp.astimezone(LOCAL_TZ)
            day = local.date()
            daily_calls[day] += 1
            daily_new[day] += point.new_tokens
            daily_sessions[day].add(session.session_id)
            key = (local.weekday(), local.hour)
            heat_calls[key] += 1
            heat_tokens[key] += point.new_tokens

        # Custo e output por modelo saem do rateio proporcional das chamadas do
        # modelo dentro da sessao -- o transcript nao repete custo por chamada.
        _spread_session_by_model(session, model_out, model_cost)

        for task in session.tasks:
            if not task.api_calls:
                continue
            moment = task.started_at or session.started_at
            if moment is not None:
                daily_tasks[moment.astimezone(LOCAL_TZ).date()] += 1

    _spread_cost_and_cache_by_day(sessions, daily_cost, daily_cache)

    overview.cache_savings_usd = max(0.0, overview.full_price_usd - overview.cost.total_usd)
    overview.projects = len(project_sessions)
    overview.active_days = len(daily_calls)
    overview.unknown_pricing_models = sorted(unknown_models)

    overview.daily = _build_daily_series(
        daily_calls, daily_new, daily_cache, daily_cost, daily_sessions, daily_tasks
    )
    overview.by_model = sorted(
        (
            ModelStat(
                model=model,
                api_calls=model_calls[model],
                new_tokens=model_new[model],
                output_tokens=model_out.get(model, 0),
                cost_usd=model_cost.get(model, 0.0),
            )
            for model in model_calls
        ),
        key=lambda stat: -stat.cost_usd,
    )
    overview.by_project = sorted(
        (
            ProjectStat(
                project_path=project,
                sessions=project_sessions[project],
                new_tokens=project_new[project],
                cost_usd=project_cost[project],
                api_calls=project_calls[project],
                last_activity=project_last.get(project),
            )
            for project in project_sessions
        ),
        key=lambda stat: -stat.new_tokens,
    )
    overview.by_tool = top_tools(tool_calls, limit=15)
    overview.by_effort = top_tools(effort_calls, limit=10)
    overview.heatmap = [
        HeatmapCell(
            weekday=key[0], hour=key[1], api_calls=value, new_tokens=heat_tokens.get(key, 0)
        )
        for key, value in sorted(heat_calls.items())
    ]
    overview.top_sessions = [
        summarize_session(session)
        for session in sorted(sessions, key=lambda item: -item.usage.new_tokens)[:10]
    ]
    return overview


def _spread_session_by_model(
    session: Session,
    model_out: dict[str, int],
    model_cost: dict[str, float],
) -> None:
    """Distribui output e custo da sessao entre os modelos usados."""
    total_calls = sum(session.models_used.values())
    if not total_calls:
        return
    for model, calls in session.models_used.items():
        share = calls / total_calls
        model_out[model] = model_out.get(model, 0) + int(session.usage.output_tokens * share)
        model_cost[model] = model_cost.get(model, 0.0) + session.cost.total_usd * share


def _spread_cost_and_cache_by_day(
    sessions: list[Session],
    daily_cost: dict[date, float],
    daily_cache: dict[date, int],
) -> None:
    """Distribui custo e leitura de cache por dia, proporcional as chamadas."""
    for session in sessions:
        points = [point for point in session.context_timeline if point.timestamp is not None]
        if not points:
            continue
        per_day: dict[date, int] = defaultdict(int)
        for point in points:
            assert point.timestamp is not None
            per_day[point.timestamp.astimezone(LOCAL_TZ).date()] += 1
        total = len(points)
        for day, calls in per_day.items():
            share = calls / total
            daily_cost[day] += session.cost.total_usd * share
            daily_cache[day] += int(session.usage.cache_read_tokens * share)


def _build_daily_series(
    daily_calls: dict[date, int],
    daily_new: dict[date, int],
    daily_cache: dict[date, int],
    daily_cost: dict[date, float],
    daily_sessions: dict[date, set[str]],
    daily_tasks: dict[date, int],
) -> list[DailyPoint]:
    if not daily_calls:
        return []
    start = min(daily_calls)
    end = max(daily_calls)
    series: list[DailyPoint] = []
    cursor = start
    while cursor <= end:
        series.append(
            DailyPoint(
                day=cursor,
                new_tokens=daily_new.get(cursor, 0),
                cache_read_tokens=daily_cache.get(cursor, 0),
                cost_usd=daily_cost.get(cursor, 0.0),
                api_calls=daily_calls.get(cursor, 0),
                sessions=len(daily_sessions.get(cursor, set())),
                tasks=daily_tasks.get(cursor, 0),
            )
        )
        cursor += timedelta(days=1)
    return series


def _min_moment(current: datetime | None, candidate: datetime | None) -> datetime | None:
    if candidate is None:
        return current
    if current is None or candidate < current:
        return candidate
    return current


def _max_moment(current: datetime | None, candidate: datetime | None) -> datetime | None:
    if candidate is None:
        return current
    if current is None or candidate > current:
        return candidate
    return current
