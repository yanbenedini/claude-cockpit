"""Testes do leitor de sessoes com cache por mtime."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from claude_cockpit.domain.entities import Account
from claude_cockpit.infrastructure.usage_reader import CachedUsageReader
from conftest import assistant, usage_block, user_prompt, write_transcript


def _account(data_dir: Path) -> Account:
    return Account(id="acc", label="Teste", data_dir=str(data_dir))


def test_loads_every_transcript_of_the_account(data_dir: Path, projects_dir: Path) -> None:
    write_transcript(projects_dir / "one.jsonl", [user_prompt("a"), assistant("req_1")])
    write_transcript(projects_dir / "two.jsonl", [user_prompt("b"), assistant("req_2")])

    sessions = CachedUsageReader().load_sessions(_account(data_dir))

    assert {item.session_id for item in sessions} == {"one", "two"}


def test_missing_projects_directory_yields_no_sessions(tmp_path: Path) -> None:
    assert CachedUsageReader().load_sessions(_account(tmp_path / "vazio")) == []


def test_load_session_finds_by_id(data_dir: Path, projects_dir: Path) -> None:
    write_transcript(projects_dir / "target.jsonl", [user_prompt("a"), assistant("req_1")])
    reader = CachedUsageReader()

    assert reader.load_session(_account(data_dir), "target") is not None
    assert reader.load_session(_account(data_dir), "ausente") is None


def test_cache_reuses_parsed_session_until_file_changes(data_dir: Path, projects_dir: Path) -> None:
    path = projects_dir / "cached.jsonl"
    write_transcript(
        path, [user_prompt("a"), assistant("req_1", usage=usage_block(output_tokens=100))]
    )
    reader = CachedUsageReader()
    account = _account(data_dir)

    first = reader.load_sessions(account)[0]
    second = reader.load_sessions(account)[0]
    assert first is second  # mesma instancia: veio do cache

    write_transcript(
        path,
        [
            user_prompt("a"),
            assistant("req_1", usage=usage_block(output_tokens=100)),
            assistant("req_2", usage=usage_block(output_tokens=250)),
        ],
    )
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime + 10))

    third = reader.load_sessions(account)[0]
    assert third is not first
    assert third.api_calls == 2
    assert third.usage.output_tokens == 350


def test_sessions_are_sorted_by_most_recent_first(data_dir: Path, projects_dir: Path) -> None:
    write_transcript(
        projects_dir / "old.jsonl",
        [
            user_prompt("a", timestamp="2026-08-10T10:00:00.000Z"),
            assistant("req_1", timestamp="2026-08-10T10:00:01.000Z"),
        ],
    )
    write_transcript(
        projects_dir / "new.jsonl",
        [
            user_prompt("b", timestamp="2026-08-17T10:00:00.000Z"),
            assistant("req_2", timestamp="2026-08-17T10:00:01.000Z"),
        ],
    )

    sessions = CachedUsageReader().load_sessions(_account(data_dir))

    assert [item.session_id for item in sessions] == ["new", "old"]


def test_session_without_timestamps_uses_file_mtime(data_dir: Path, projects_dir: Path) -> None:
    """Sem timestamp proprio, a data do arquivo ordena a sessao."""
    path = projects_dir / "sem-data.jsonl"
    write_transcript(path, [{"type": "mode", "mode": "normal", "sessionId": "sem-data"}])

    sessions = CachedUsageReader().load_sessions(_account(data_dir))

    assert len(sessions) == 1
    session = sessions[0]
    assert session.ended_at is not None
    assert session.ended_at.timestamp() == pytest.approx(path.stat().st_mtime, abs=2)
