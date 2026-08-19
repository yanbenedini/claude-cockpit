"""Testes das agregacoes de metricas."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from claude_cockpit.domain.metrics import build_overview, summarize_session
from claude_cockpit.infrastructure.transcript_reader import TranscriptParser
from conftest import assistant, usage_block, user_prompt, write_transcript

REFERENCE = date(2026, 8, 18)


def _session(tmp_path: Path, name: str, entries: list[dict[str, object]]) -> object:
    path = tmp_path / f"{name}.jsonl"
    write_transcript(path, entries)
    parsed = TranscriptParser(reference_date=REFERENCE).parse(path, "-home-tester-project")
    assert parsed is not None
    return parsed


def test_overview_of_empty_account_is_zeroed() -> None:
    overview = build_overview("acc", [])
    assert overview.sessions == 0
    assert overview.usage.new_tokens == 0
    assert overview.cost.total_usd == 0.0
    assert overview.daily == []


def test_overview_sums_sessions(tmp_path: Path) -> None:
    first = _session(
        tmp_path,
        "a",
        [user_prompt("um"), assistant("req_1", usage=usage_block(output_tokens=100))],
    )
    second = _session(
        tmp_path,
        "b",
        [user_prompt("dois"), assistant("req_2", usage=usage_block(output_tokens=300))],
    )

    overview = build_overview("acc", [first, second])  # type: ignore[list-item]

    assert overview.sessions == 2
    assert overview.api_calls == 2
    assert overview.tasks == 2
    assert overview.usage.output_tokens == 400
    assert overview.usage.new_tokens == 420


def test_overview_task_and_session_averages(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "c",
        [
            user_prompt("um"),
            assistant("req_1", usage=usage_block(input_tokens=0, output_tokens=100)),
            user_prompt("dois"),
            assistant("req_2", usage=usage_block(input_tokens=0, output_tokens=300)),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]

    assert overview.tasks == 2
    assert overview.avg_tokens_per_task == pytest.approx(200.0)
    assert overview.avg_tokens_per_session == pytest.approx(400.0)


def test_cache_read_ratio_and_savings(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "d",
        [
            user_prompt("um"),
            assistant(
                "req_1",
                model="claude-opus-5",
                usage=usage_block(input_tokens=0, output_tokens=0, cache_read=900_000),
            ),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]

    assert overview.cache_read_ratio == pytest.approx(1.0, rel=1e-3)
    # Preco cheio 900k * 5/1M = 4.50; com cache 0.1x = 0.45; economia 4.05.
    assert overview.cache_savings_usd == pytest.approx(4.05, rel=1e-3)


def test_daily_series_is_continuous(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "e",
        [
            user_prompt("um", timestamp="2026-08-10T10:00:00.000Z"),
            assistant("req_1", timestamp="2026-08-10T10:00:01.000Z"),
            assistant("req_2", timestamp="2026-08-13T11:00:00.000Z"),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]
    days = [point.day.isoformat() for point in overview.daily]

    assert days == ["2026-08-10", "2026-08-11", "2026-08-12", "2026-08-13"]
    assert overview.active_days == 2


def test_daily_cost_sums_back_to_total(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "f",
        [
            user_prompt("um", timestamp="2026-08-10T10:00:00.000Z"),
            assistant("req_1", timestamp="2026-08-10T10:00:01.000Z"),
            assistant("req_2", timestamp="2026-08-11T10:00:01.000Z"),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]
    total_daily = sum(point.cost_usd for point in overview.daily)

    assert total_daily == pytest.approx(overview.cost.total_usd, rel=1e-9)


def test_by_model_and_by_tool_rankings(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "g",
        [
            user_prompt("um"),
            assistant("req_1", model="claude-opus-5", tools=("Bash", "Bash", "Read")),
            assistant("req_2", model="claude-sonnet-5", tools=("Bash",)),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]

    tools = {stat.tool: stat.calls for stat in overview.by_tool}
    assert tools == {"Bash": 3, "Read": 1}
    assert {stat.model for stat in overview.by_model} == {"claude-opus-5", "claude-sonnet-5"}
    assert sum(stat.cost_usd for stat in overview.by_model) == pytest.approx(
        overview.cost.total_usd, rel=1e-9
    )


def test_heatmap_cells_use_weekday_and_hour(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "h",
        [
            user_prompt("um", timestamp="2026-08-18T14:30:00.000Z"),
            assistant("req_1", timestamp="2026-08-18T14:30:05.000Z"),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]

    assert len(overview.heatmap) == 1
    cell = overview.heatmap[0]
    assert cell.weekday == 1  # 2026-08-18 e terca-feira
    assert cell.hour == 11  # 14:30 UTC = 11:30 em America/Sao_Paulo (UTC-3)
    assert cell.api_calls == 1


def test_heatmap_converts_utc_midnight_crossing_to_previous_local_day(tmp_path: Path) -> None:
    """01:30 UTC de quarta ainda e terca a noite em Sao Paulo (UTC-3)."""
    session = _session(
        tmp_path,
        "i",
        [
            user_prompt("um", timestamp="2026-08-19T01:30:00.000Z"),
            assistant("req_1", timestamp="2026-08-19T01:30:05.000Z"),
        ],
    )

    overview = build_overview("acc", [session])  # type: ignore[list-item]

    assert len(overview.heatmap) == 1
    cell = overview.heatmap[0]
    assert cell.weekday == 1  # ainda terca-feira em horario local
    assert cell.hour == 22


def test_summarize_session_exposes_peak_percent(tmp_path: Path) -> None:
    session = _session(
        tmp_path,
        "i",
        [
            user_prompt("um"),
            assistant(
                "req_1",
                model="claude-opus-5",
                usage=usage_block(cache_read=500_000, output_tokens=0),
            ),
        ],
    )

    summary = summarize_session(session)  # type: ignore[arg-type]

    assert summary.context_window == 1_000_000
    assert summary.peak_context_percent == pytest.approx(50.001, rel=1e-3)


def test_projects_are_grouped(tmp_path: Path) -> None:
    first = _session(
        tmp_path, "j", [user_prompt("um"), assistant("req_1", usage=usage_block(output_tokens=10))]
    )
    second = _session(
        tmp_path, "k", [user_prompt("um"), assistant("req_2", usage=usage_block(output_tokens=10))]
    )

    overview = build_overview("acc", [first, second])  # type: ignore[list-item]

    assert overview.projects == 1
    assert overview.by_project[0].sessions == 2
