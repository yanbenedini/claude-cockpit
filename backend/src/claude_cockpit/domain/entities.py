"""Entidades de dominio do dashboard.

Regras que valem para todo o modelo:

* ``new_tokens`` (input + escrita de cache + output) e o gasto real de uma chamada.
  Leituras de cache sao historico reenviado e seriam contadas de novo em cada
  chamada, por isso ficam fora desse total e aparecem em campo separado.
* Uma *task* comeca em um prompt real do usuario e termina no proximo. Todas as
  chamadas de API entre os dois pertencem a mesma task.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from claude_cockpit.domain.pricing import CostBreakdown


@dataclass(frozen=True, slots=True)
class TokenUsage:
    """Contagem de tokens de uma ou mais chamadas de API."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_5m_tokens: int = 0
    cache_write_1h_tokens: int = 0
    cache_read_tokens: int = 0
    thinking_tokens: int = 0

    @property
    def cache_write_tokens(self) -> int:
        return self.cache_write_5m_tokens + self.cache_write_1h_tokens

    @property
    def new_tokens(self) -> int:
        """Tokens realmente novos -- exclui leitura de cache."""
        return self.input_tokens + self.cache_write_tokens + self.output_tokens

    @property
    def total_input_tokens(self) -> int:
        """Tamanho do prompt enviado, incluindo o que veio do cache."""
        return self.input_tokens + self.cache_write_tokens + self.cache_read_tokens

    @property
    def processed_tokens(self) -> int:
        return self.total_input_tokens + self.output_tokens

    def merge(self, other: TokenUsage) -> TokenUsage:
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_write_5m_tokens=self.cache_write_5m_tokens + other.cache_write_5m_tokens,
            cache_write_1h_tokens=self.cache_write_1h_tokens + other.cache_write_1h_tokens,
            cache_read_tokens=self.cache_read_tokens + other.cache_read_tokens,
            thinking_tokens=self.thinking_tokens + other.thinking_tokens,
        )


@dataclass(frozen=True, slots=True)
class ApiCall:
    """Uma resposta de API registrada no transcript."""

    request_id: str
    timestamp: datetime | None
    model: str | None
    usage: TokenUsage
    cost: CostBreakdown
    effort: str | None = None
    is_sidechain: bool = False
    pricing_known: bool = True
    tools_used: tuple[str, ...] = ()
    stop_reason: str | None = None


@dataclass(slots=True)
class Task:
    """Bloco de trabalho entre dois prompts do usuario."""

    index: int
    prompt_preview: str
    started_at: datetime | None = None
    ended_at: datetime | None = None
    #: Bytes que a task ocupa no transcript -- e o que a exclusao libera.
    size_bytes: int = 0
    usage: TokenUsage = field(default_factory=TokenUsage)
    cost: CostBreakdown = field(default_factory=CostBreakdown)
    api_calls: int = 0
    tools_used: dict[str, int] = field(default_factory=dict)
    #: Chamadas por modelo. Uma task pode trocar de modelo no meio.
    models_used: dict[str, int] = field(default_factory=dict)
    duration_ms: int = 0

    @property
    def duration_seconds(self) -> float:
        if self.duration_ms:
            return self.duration_ms / 1000
        if self.started_at and self.ended_at:
            return max(0.0, (self.ended_at - self.started_at).total_seconds())
        return 0.0


@dataclass(slots=True)
class Session:
    """Uma sessao do Claude Code (um arquivo de transcript)."""

    session_id: str
    project_slug: str
    project_path: str
    title: str | None = None
    size_bytes: int = 0
    started_at: datetime | None = None
    ended_at: datetime | None = None
    usage: TokenUsage = field(default_factory=TokenUsage)
    cost: CostBreakdown = field(default_factory=CostBreakdown)
    full_price_usd: float = 0.0
    api_calls: int = 0
    user_prompts: int = 0
    tasks: list[Task] = field(default_factory=list)
    tools_used: dict[str, int] = field(default_factory=dict)
    models_used: dict[str, int] = field(default_factory=dict)
    efforts_used: dict[str, int] = field(default_factory=dict)
    git_branches: set[str] = field(default_factory=set)
    cli_versions: set[str] = field(default_factory=set)
    #: Todos os cwd vistos. O projeto e o primeiro; os demais sao navegacao.
    working_dirs: list[str] = field(default_factory=list)
    peak_context_tokens: int = 0
    context_window: int = 200_000
    context_timeline: list[ContextPoint] = field(default_factory=list)
    sidechain_calls: int = 0
    unknown_pricing_models: set[str] = field(default_factory=set)
    total_turn_duration_ms: int = 0

    @property
    def duration_seconds(self) -> float:
        if self.started_at and self.ended_at:
            return max(0.0, (self.ended_at - self.started_at).total_seconds())
        return 0.0

    @property
    def peak_context_percent(self) -> float:
        if not self.context_window:
            return 0.0
        return min(100.0, self.peak_context_tokens / self.context_window * 100)

    @property
    def cache_savings_usd(self) -> float:
        """Quanto o cache economizou frente a pagar tudo a preco cheio."""
        return max(0.0, self.full_price_usd - self.cost.total_usd)


@dataclass(frozen=True, slots=True)
class ContextPoint:
    """Ponto da evolucao da janela de contexto dentro de uma sessao."""

    timestamp: datetime | None
    call_index: int
    context_tokens: int
    context_percent: float
    new_tokens: int
    model: str | None


@dataclass(frozen=True, slots=True)
class TrashedItem:
    """Transcript movido para a lixeira, ainda restauravel."""

    trash_id: str
    session_id: str
    project_slug: str
    account_id: str
    reason: str
    size_bytes: int
    deleted_at: datetime
    original_path: str


@dataclass(frozen=True, slots=True)
class Plugin:
    """Plugin do Claude Code instalado no diretorio de dados de uma conta."""

    key: str
    name: str
    marketplace: str
    version: str
    scope: str
    enabled: bool
    description: str | None = None
    author: str | None = None
    homepage: str | None = None
    marketplace_repo: str | None = None
    installed_at: datetime | None = None
    last_updated: datetime | None = None


@dataclass(frozen=True, slots=True)
class Account:
    """Uma conta Claude registrada no dashboard."""

    id: str
    label: str
    data_dir: str
    email: str | None = None
    display_name: str | None = None
    organization_uuid: str | None = None
    seat_tier: str | None = None
    billing_type: str | None = None
    account_uuid: str | None = None
    is_auto_detected: bool = False
    available: bool = True
