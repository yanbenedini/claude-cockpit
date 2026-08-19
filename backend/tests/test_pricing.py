"""Testes da tabela de precos e do calculo de custo."""

from __future__ import annotations

from datetime import date

import pytest

from claude_cockpit.domain import pricing


def test_resolve_returns_known_flag_for_catalog_model() -> None:
    price, known = pricing.resolve("claude-opus-5")
    assert known is True
    assert price.input_per_mtok == 5.0
    assert price.output_per_mtok == 25.0


def test_resolve_falls_back_and_flags_unknown_model() -> None:
    price, known = pricing.resolve("claude-made-up-9")
    assert known is False
    assert price is pricing.FALLBACK_PRICE


def test_sonnet_5_uses_intro_price_until_end_date() -> None:
    sonnet = pricing.CATALOG["claude-sonnet-5"]
    assert sonnet.input_price(date(2026, 8, 18)) == 2.0
    assert sonnet.output_price(date(2026, 8, 18)) == 10.0


def test_sonnet_5_reverts_to_standard_price_after_intro() -> None:
    sonnet = pricing.CATALOG["claude-sonnet-5"]
    assert sonnet.input_price(date(2026, 9, 1)) == 3.0
    assert sonnet.output_price(date(2026, 9, 1)) == 15.0


def test_cache_multipliers_match_documented_rates() -> None:
    assert pricing.CACHE_READ_MULTIPLIER == 0.1
    assert pricing.CACHE_WRITE_5M_MULTIPLIER == 1.25
    assert pricing.CACHE_WRITE_1H_MULTIPLIER == 2.0


def test_estimate_cost_applies_each_multiplier() -> None:
    # Opus 5: 5 USD/MTok input, 25 USD/MTok output.
    cost = pricing.estimate_cost(
        model_id="claude-opus-5",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
        cache_write_5m_tokens=1_000_000,
        cache_write_1h_tokens=1_000_000,
        cache_read_tokens=1_000_000,
        reference=date(2026, 8, 18),
    )
    assert cost.input_usd == pytest.approx(5.0)
    assert cost.output_usd == pytest.approx(25.0)
    # 5 * 1.25 + 5 * 2.0
    assert cost.cache_write_usd == pytest.approx(16.25)
    assert cost.cache_read_usd == pytest.approx(0.5)
    assert cost.total_usd == pytest.approx(46.75)


def test_cache_read_is_ten_times_cheaper_than_fresh_input() -> None:
    fresh = pricing.estimate_cost(
        model_id="claude-opus-5",
        input_tokens=100_000,
        output_tokens=0,
        cache_write_5m_tokens=0,
        cache_write_1h_tokens=0,
        cache_read_tokens=0,
        reference=date(2026, 8, 18),
    )
    cached = pricing.estimate_cost(
        model_id="claude-opus-5",
        input_tokens=0,
        output_tokens=0,
        cache_write_5m_tokens=0,
        cache_write_1h_tokens=0,
        cache_read_tokens=100_000,
        reference=date(2026, 8, 18),
    )
    assert cached.total_usd == pytest.approx(fresh.total_usd * 0.1)


def test_full_price_cost_ignores_cache_discount() -> None:
    value = pricing.full_price_cost(
        model_id="claude-opus-5",
        total_input_tokens=1_000_000,
        output_tokens=0,
        reference=date(2026, 8, 18),
    )
    assert value == pytest.approx(5.0)


def test_context_window_for_haiku_is_smaller() -> None:
    assert pricing.context_window_for("claude-haiku-4-5") == 200_000
    assert pricing.context_window_for("claude-opus-5") == 1_000_000


def test_cost_breakdown_merge_sums_every_category() -> None:
    left = pricing.CostBreakdown(1.0, 2.0, 3.0, 4.0)
    right = pricing.CostBreakdown(0.5, 0.5, 0.5, 0.5)
    merged = left.merge(right)
    assert merged.input_usd == 1.5
    assert merged.total_usd == pytest.approx(12.0)
