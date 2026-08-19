"""DTOs Pydantic da borda HTTP -- apenas forma, sem regra de negocio."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from claude_cockpit.domain.entities import Account, Plugin, Session, TokenUsage, TrashedItem
from claude_cockpit.domain.metrics import (
    AccountOverview,
    DailyPoint,
    HeatmapCell,
    ModelStat,
    ProjectStat,
    SessionSummary,
    ToolStat,
)
from claude_cockpit.domain.pricing import CATALOG, CostBreakdown
from claude_cockpit.infrastructure.transcript_writer import DeleteOutcome


class AccountOut(BaseModel):
    id: str
    label: str
    data_dir: str
    email: str | None = None
    display_name: str | None = None
    organization_uuid: str | None = None
    seat_tier: str | None = None
    billing_type: str | None = None
    is_auto_detected: bool = False
    available: bool = True

    @classmethod
    def of(cls, account: Account) -> AccountOut:
        return cls(
            id=account.id,
            label=account.label,
            data_dir=account.data_dir,
            email=account.email,
            display_name=account.display_name,
            organization_uuid=account.organization_uuid,
            seat_tier=account.seat_tier,
            billing_type=account.billing_type,
            is_auto_detected=account.is_auto_detected,
            available=account.available,
        )


class RegisterAccountIn(BaseModel):
    data_dir: str = Field(min_length=1, description="Caminho do diretorio de dados do Claude Code")
    label: str | None = Field(default=None, max_length=120)


class RenameAccountIn(BaseModel):
    label: str = Field(min_length=1, max_length=120)


class TokenUsageOut(BaseModel):
    input_tokens: int
    output_tokens: int
    cache_write_tokens: int
    cache_write_5m_tokens: int
    cache_write_1h_tokens: int
    cache_read_tokens: int
    thinking_tokens: int
    new_tokens: int
    total_input_tokens: int
    processed_tokens: int

    @classmethod
    def of(cls, usage: TokenUsage) -> TokenUsageOut:
        return cls(
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            cache_write_5m_tokens=usage.cache_write_5m_tokens,
            cache_write_1h_tokens=usage.cache_write_1h_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            thinking_tokens=usage.thinking_tokens,
            new_tokens=usage.new_tokens,
            total_input_tokens=usage.total_input_tokens,
            processed_tokens=usage.processed_tokens,
        )


class CostOut(BaseModel):
    input_usd: float
    output_usd: float
    cache_write_usd: float
    cache_read_usd: float
    total_usd: float

    @classmethod
    def of(cls, cost: CostBreakdown) -> CostOut:
        return cls(
            input_usd=cost.input_usd,
            output_usd=cost.output_usd,
            cache_write_usd=cost.cache_write_usd,
            cache_read_usd=cost.cache_read_usd,
            total_usd=cost.total_usd,
        )


class ToolStatOut(BaseModel):
    tool: str
    calls: int

    @classmethod
    def of(cls, stat: ToolStat) -> ToolStatOut:
        return cls(tool=stat.tool, calls=stat.calls)


class DailyPointOut(BaseModel):
    day: str
    new_tokens: int
    cache_read_tokens: int
    cost_usd: float
    api_calls: int
    sessions: int
    tasks: int

    @classmethod
    def of(cls, point: DailyPoint) -> DailyPointOut:
        return cls(
            day=point.day.isoformat(),
            new_tokens=point.new_tokens,
            cache_read_tokens=point.cache_read_tokens,
            cost_usd=point.cost_usd,
            api_calls=point.api_calls,
            sessions=point.sessions,
            tasks=point.tasks,
        )


class ModelStatOut(BaseModel):
    model: str
    display_name: str
    api_calls: int
    new_tokens: int
    output_tokens: int
    cost_usd: float
    pricing_known: bool

    @classmethod
    def of(cls, stat: ModelStat) -> ModelStatOut:
        price = CATALOG.get(stat.model)
        return cls(
            model=stat.model,
            display_name=price.display_name if price else stat.model,
            api_calls=stat.api_calls,
            new_tokens=stat.new_tokens,
            output_tokens=stat.output_tokens,
            cost_usd=stat.cost_usd,
            pricing_known=price is not None,
        )


class ProjectStatOut(BaseModel):
    project_path: str
    sessions: int
    new_tokens: int
    cost_usd: float
    api_calls: int
    last_activity: datetime | None

    @classmethod
    def of(cls, stat: ProjectStat) -> ProjectStatOut:
        return cls(
            project_path=stat.project_path,
            sessions=stat.sessions,
            new_tokens=stat.new_tokens,
            cost_usd=stat.cost_usd,
            api_calls=stat.api_calls,
            last_activity=stat.last_activity,
        )


class HeatmapCellOut(BaseModel):
    weekday: int
    hour: int
    api_calls: int
    new_tokens: int

    @classmethod
    def of(cls, cell: HeatmapCell) -> HeatmapCellOut:
        return cls(
            weekday=cell.weekday,
            hour=cell.hour,
            api_calls=cell.api_calls,
            new_tokens=cell.new_tokens,
        )


class SessionSummaryOut(BaseModel):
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
    top_tools: list[ToolStatOut]
    git_branches: list[str]
    has_unknown_pricing: bool

    @classmethod
    def of(cls, summary: SessionSummary) -> SessionSummaryOut:
        return cls(
            session_id=summary.session_id,
            title=summary.title,
            project_path=summary.project_path,
            size_bytes=summary.size_bytes,
            started_at=summary.started_at,
            ended_at=summary.ended_at,
            duration_seconds=summary.duration_seconds,
            new_tokens=summary.new_tokens,
            cache_read_tokens=summary.cache_read_tokens,
            processed_tokens=summary.processed_tokens,
            cost_usd=summary.cost_usd,
            cache_savings_usd=summary.cache_savings_usd,
            api_calls=summary.api_calls,
            tasks=summary.tasks,
            peak_context_tokens=summary.peak_context_tokens,
            peak_context_percent=summary.peak_context_percent,
            context_window=summary.context_window,
            models=summary.models,
            top_tools=[ToolStatOut.of(item) for item in summary.top_tools],
            git_branches=summary.git_branches,
            has_unknown_pricing=summary.has_unknown_pricing,
        )


class OverviewOut(BaseModel):
    account_id: str
    usage: TokenUsageOut
    cost: CostOut
    full_price_usd: float
    cache_savings_usd: float
    cache_read_ratio: float
    sessions: int
    api_calls: int
    tasks: int
    projects: int
    active_days: int
    first_activity: datetime | None
    last_activity: datetime | None
    total_duration_seconds: float
    avg_tokens_per_task: float
    avg_tokens_per_session: float
    avg_cost_per_task: float
    daily: list[DailyPointOut]
    by_model: list[ModelStatOut]
    by_project: list[ProjectStatOut]
    by_tool: list[ToolStatOut]
    by_effort: list[ToolStatOut]
    heatmap: list[HeatmapCellOut]
    top_sessions: list[SessionSummaryOut]
    unknown_pricing_models: list[str]

    @classmethod
    def of(cls, overview: AccountOverview) -> OverviewOut:
        return cls(
            account_id=overview.account_id,
            usage=TokenUsageOut.of(overview.usage),
            cost=CostOut.of(overview.cost),
            full_price_usd=overview.full_price_usd,
            cache_savings_usd=overview.cache_savings_usd,
            cache_read_ratio=overview.cache_read_ratio,
            sessions=overview.sessions,
            api_calls=overview.api_calls,
            tasks=overview.tasks,
            projects=overview.projects,
            active_days=overview.active_days,
            first_activity=overview.first_activity,
            last_activity=overview.last_activity,
            total_duration_seconds=overview.total_duration_seconds,
            avg_tokens_per_task=overview.avg_tokens_per_task,
            avg_tokens_per_session=overview.avg_tokens_per_session,
            avg_cost_per_task=overview.avg_cost_per_task,
            daily=[DailyPointOut.of(item) for item in overview.daily],
            by_model=[ModelStatOut.of(item) for item in overview.by_model],
            by_project=[ProjectStatOut.of(item) for item in overview.by_project],
            by_tool=[ToolStatOut.of(item) for item in overview.by_tool],
            by_effort=[ToolStatOut.of(item) for item in overview.by_effort],
            heatmap=[HeatmapCellOut.of(item) for item in overview.heatmap],
            top_sessions=[SessionSummaryOut.of(item) for item in overview.top_sessions],
            unknown_pricing_models=overview.unknown_pricing_models,
        )


class TaskOut(BaseModel):
    index: int
    prompt_preview: str
    size_bytes: int
    started_at: datetime | None
    ended_at: datetime | None
    duration_seconds: float
    usage: TokenUsageOut
    cost: CostOut
    api_calls: int
    tools_used: list[ToolStatOut]
    models_used: list[ToolStatOut]


class ContextPointOut(BaseModel):
    timestamp: datetime | None
    call_index: int
    context_tokens: int
    context_percent: float
    new_tokens: int
    model: str | None


class SessionDetailOut(BaseModel):
    session_id: str
    title: str | None
    project_path: str
    project_slug: str
    size_bytes: int
    started_at: datetime | None
    ended_at: datetime | None
    duration_seconds: float
    usage: TokenUsageOut
    cost: CostOut
    full_price_usd: float
    cache_savings_usd: float
    api_calls: int
    user_prompts: int
    sidechain_calls: int
    peak_context_tokens: int
    peak_context_percent: float
    context_window: int
    models_used: list[ToolStatOut]
    efforts_used: list[ToolStatOut]
    tools_used: list[ToolStatOut]
    git_branches: list[str]
    cli_versions: list[str]
    working_dirs: list[str]
    unknown_pricing_models: list[str]
    tasks: list[TaskOut]
    context_timeline: list[ContextPointOut]

    @classmethod
    def of(cls, session: Session) -> SessionDetailOut:
        return cls(
            session_id=session.session_id,
            title=session.title,
            project_path=session.project_path,
            project_slug=session.project_slug,
            size_bytes=session.size_bytes,
            started_at=session.started_at,
            ended_at=session.ended_at,
            duration_seconds=session.duration_seconds,
            usage=TokenUsageOut.of(session.usage),
            cost=CostOut.of(session.cost),
            full_price_usd=session.full_price_usd,
            cache_savings_usd=session.cache_savings_usd,
            api_calls=session.api_calls,
            user_prompts=session.user_prompts,
            sidechain_calls=session.sidechain_calls,
            peak_context_tokens=session.peak_context_tokens,
            peak_context_percent=session.peak_context_percent,
            context_window=session.context_window,
            models_used=[
                ToolStatOut(tool=name, calls=count)
                for name, count in sorted(session.models_used.items(), key=lambda kv: -kv[1])
            ],
            efforts_used=[
                ToolStatOut(tool=name, calls=count)
                for name, count in sorted(session.efforts_used.items(), key=lambda kv: -kv[1])
            ],
            tools_used=[
                ToolStatOut(tool=name, calls=count)
                for name, count in sorted(session.tools_used.items(), key=lambda kv: -kv[1])
            ],
            git_branches=sorted(session.git_branches),
            cli_versions=sorted(session.cli_versions),
            working_dirs=session.working_dirs,
            unknown_pricing_models=sorted(session.unknown_pricing_models),
            tasks=[
                TaskOut(
                    index=task.index,
                    prompt_preview=task.prompt_preview,
                    size_bytes=task.size_bytes,
                    started_at=task.started_at,
                    ended_at=task.ended_at,
                    duration_seconds=task.duration_seconds,
                    usage=TokenUsageOut.of(task.usage),
                    cost=CostOut.of(task.cost),
                    api_calls=task.api_calls,
                    tools_used=[
                        ToolStatOut(tool=name, calls=count)
                        for name, count in sorted(task.tools_used.items(), key=lambda kv: -kv[1])
                    ],
                    models_used=[
                        ToolStatOut(tool=name, calls=count)
                        for name, count in sorted(task.models_used.items(), key=lambda kv: -kv[1])
                    ],
                )
                for task in session.tasks
            ],
            context_timeline=[
                ContextPointOut(
                    timestamp=point.timestamp,
                    call_index=point.call_index,
                    context_tokens=point.context_tokens,
                    context_percent=point.context_percent,
                    new_tokens=point.new_tokens,
                    model=point.model,
                )
                for point in session.context_timeline
            ],
        )


class ModelPriceOut(BaseModel):
    model: str
    display_name: str
    input_per_mtok: float
    output_per_mtok: float
    context_window: int


class PricingOut(BaseModel):
    reference_date: str
    cache_read_multiplier: float
    cache_write_5m_multiplier: float
    cache_write_1h_multiplier: float
    models: list[ModelPriceOut]


class DeleteOutcomeOut(BaseModel):
    """Resultado de uma exclusao."""

    session_id: str
    bytes_freed: int
    moved_to_trash: bool
    trash_id: str | None
    resume_broken: bool
    removed_lines: int

    @classmethod
    def of(cls, outcome: DeleteOutcome) -> DeleteOutcomeOut:
        return cls(
            session_id=outcome.session_id,
            bytes_freed=outcome.bytes_freed,
            moved_to_trash=outcome.moved_to_trash,
            trash_id=outcome.trash_id,
            resume_broken=outcome.resume_broken,
            removed_lines=outcome.removed_lines,
        )


class TrashedItemOut(BaseModel):
    trash_id: str
    session_id: str
    project_slug: str
    account_id: str
    reason: str
    size_bytes: int
    deleted_at: datetime
    original_path: str

    @classmethod
    def of(cls, item: TrashedItem) -> TrashedItemOut:
        return cls(
            trash_id=item.trash_id,
            session_id=item.session_id,
            project_slug=item.project_slug,
            account_id=item.account_id,
            reason=item.reason,
            size_bytes=item.size_bytes,
            deleted_at=item.deleted_at,
            original_path=item.original_path,
        )


class TrashOut(BaseModel):
    delete_enabled: bool
    total_bytes: int
    items: list[TrashedItemOut]


class PurgeOut(BaseModel):
    bytes_freed: int


class PluginOut(BaseModel):
    key: str
    name: str
    marketplace: str
    version: str
    scope: str
    enabled: bool
    description: str | None
    author: str | None
    homepage: str | None
    marketplace_repo: str | None
    installed_at: datetime | None
    last_updated: datetime | None

    @classmethod
    def of(cls, plugin: Plugin) -> PluginOut:
        return cls(
            key=plugin.key,
            name=plugin.name,
            marketplace=plugin.marketplace,
            version=plugin.version,
            scope=plugin.scope,
            enabled=plugin.enabled,
            description=plugin.description,
            author=plugin.author,
            homepage=plugin.homepage,
            marketplace_repo=plugin.marketplace_repo,
            installed_at=plugin.installed_at,
            last_updated=plugin.last_updated,
        )
