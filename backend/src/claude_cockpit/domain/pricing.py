"""Tabela de precos da API Claude e calculo de custo estimado.

Os valores sao as tarifas de primeira parte da API Anthropic (USD por milhao de
tokens). O dashboard usa esta tabela para estimar quanto uma sessao teria custado
se fosse paga por credito de API -- assinaturas Pro/Max/Team nao sao cobradas
assim, portanto o numero e sempre uma referencia, nunca uma fatura.

Multiplicadores de cache aplicados sobre o preco de input:

* leitura de cache: 0.1x
* escrita de cache com TTL de 5 minutos: 1.25x
* escrita de cache com TTL de 1 hora: 2.0x
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

CACHE_READ_MULTIPLIER = 0.1
CACHE_WRITE_5M_MULTIPLIER = 1.25
CACHE_WRITE_1H_MULTIPLIER = 2.0

_MILLION = 1_000_000


@dataclass(frozen=True, slots=True)
class ModelPrice:
    """Preco por milhao de tokens de um modelo."""

    model_id: str
    display_name: str
    input_per_mtok: float
    output_per_mtok: float
    context_window: int
    intro_input_per_mtok: float | None = None
    intro_output_per_mtok: float | None = None
    intro_ends_on: date | None = None

    def input_price(self, reference: date) -> float:
        if self.intro_input_per_mtok is not None and self._intro_active(reference):
            return self.intro_input_per_mtok
        return self.input_per_mtok

    def output_price(self, reference: date) -> float:
        if self.intro_output_per_mtok is not None and self._intro_active(reference):
            return self.intro_output_per_mtok
        return self.output_per_mtok

    def _intro_active(self, reference: date) -> bool:
        return self.intro_ends_on is not None and reference <= self.intro_ends_on


_SONNET_5_INTRO_END = date(2026, 8, 31)

CATALOG: dict[str, ModelPrice] = {
    "claude-fable-5": ModelPrice("claude-fable-5", "Fable 5", 10.0, 50.0, 1_000_000),
    "claude-mythos-5": ModelPrice("claude-mythos-5", "Mythos 5", 10.0, 50.0, 1_000_000),
    "claude-opus-5": ModelPrice("claude-opus-5", "Opus 5", 5.0, 25.0, 1_000_000),
    "claude-opus-4-8": ModelPrice("claude-opus-4-8", "Opus 4.8", 5.0, 25.0, 1_000_000),
    "claude-opus-4-7": ModelPrice("claude-opus-4-7", "Opus 4.7", 5.0, 25.0, 1_000_000),
    "claude-opus-4-6": ModelPrice("claude-opus-4-6", "Opus 4.6", 5.0, 25.0, 1_000_000),
    "claude-sonnet-5": ModelPrice(
        "claude-sonnet-5",
        "Sonnet 5",
        3.0,
        15.0,
        1_000_000,
        intro_input_per_mtok=2.0,
        intro_output_per_mtok=10.0,
        intro_ends_on=_SONNET_5_INTRO_END,
    ),
    "claude-sonnet-4-6": ModelPrice("claude-sonnet-4-6", "Sonnet 4.6", 3.0, 15.0, 1_000_000),
    "claude-haiku-4-5": ModelPrice("claude-haiku-4-5", "Haiku 4.5", 1.0, 5.0, 200_000),
}

#: Usado quando o modelo nao esta no catalogo. O custo continua sendo calculado,
#: mas a sessao e marcada para que a interface avise que o valor e aproximado.
FALLBACK_PRICE = ModelPrice("unknown", "Desconhecido", 3.0, 15.0, 200_000)


def resolve(model_id: str | None) -> tuple[ModelPrice, bool]:
    """Retorna o preco do modelo e se ele e conhecido."""
    if model_id and model_id in CATALOG:
        return CATALOG[model_id], True
    return FALLBACK_PRICE, False


def context_window_for(model_id: str | None) -> int:
    price, _ = resolve(model_id)
    return price.context_window


@dataclass(frozen=True, slots=True)
class CostBreakdown:
    """Custo estimado decomposto por categoria de token."""

    input_usd: float = 0.0
    output_usd: float = 0.0
    cache_write_usd: float = 0.0
    cache_read_usd: float = 0.0

    @property
    def total_usd(self) -> float:
        return self.input_usd + self.output_usd + self.cache_write_usd + self.cache_read_usd

    def merge(self, other: CostBreakdown) -> CostBreakdown:
        return CostBreakdown(
            input_usd=self.input_usd + other.input_usd,
            output_usd=self.output_usd + other.output_usd,
            cache_write_usd=self.cache_write_usd + other.cache_write_usd,
            cache_read_usd=self.cache_read_usd + other.cache_read_usd,
        )


def estimate_cost(
    *,
    model_id: str | None,
    input_tokens: int,
    output_tokens: int,
    cache_write_5m_tokens: int,
    cache_write_1h_tokens: int,
    cache_read_tokens: int,
    reference: date,
) -> CostBreakdown:
    """Calcula o custo estimado de uma chamada de API."""
    price, _ = resolve(model_id)
    input_rate = price.input_price(reference) / _MILLION
    output_rate = price.output_price(reference) / _MILLION

    cache_write = (
        cache_write_5m_tokens * input_rate * CACHE_WRITE_5M_MULTIPLIER
        + cache_write_1h_tokens * input_rate * CACHE_WRITE_1H_MULTIPLIER
    )
    return CostBreakdown(
        input_usd=input_tokens * input_rate,
        output_usd=output_tokens * output_rate,
        cache_write_usd=cache_write,
        cache_read_usd=cache_read_tokens * input_rate * CACHE_READ_MULTIPLIER,
    )


def full_price_cost(
    *,
    model_id: str | None,
    total_input_tokens: int,
    output_tokens: int,
    reference: date,
) -> float:
    """Custo se nada tivesse vindo do cache -- base para medir a economia."""
    price, _ = resolve(model_id)
    return (
        total_input_tokens * price.input_price(reference) / _MILLION
        + output_tokens * price.output_price(reference) / _MILLION
    )
