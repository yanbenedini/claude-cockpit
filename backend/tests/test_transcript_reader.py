"""Testes do parser de transcript -- o coracao da contagem de tokens."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from claude_cockpit.infrastructure.transcript_reader import (
    TranscriptParser,
    decode_project_slug,
    is_user_prompt,
)
from conftest import assistant, tool_result, usage_block, user_prompt, write_transcript

REFERENCE = date(2026, 8, 18)


@pytest.fixture
def parser() -> TranscriptParser:
    return TranscriptParser(reference_date=REFERENCE)


def test_duplicated_request_id_is_counted_once(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s1.jsonl"
    call = assistant("req_1", usage=usage_block(input_tokens=10, output_tokens=90))
    write_transcript(path, [user_prompt("oi"), call, call, call])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.api_calls == 1
    assert session.usage.new_tokens == 100


def test_tool_result_does_not_start_new_task(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s2.jsonl"
    write_transcript(
        path,
        [
            user_prompt("faz algo"),
            assistant("req_1", usage=usage_block(input_tokens=0, output_tokens=50)),
            tool_result(),
            assistant("req_2", usage=usage_block(input_tokens=0, output_tokens=70)),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert len(session.tasks) == 1
    assert session.tasks[0].api_calls == 2
    assert session.tasks[0].usage.new_tokens == 120


def test_task_totals_sum_to_session_total(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s3.jsonl"
    write_transcript(
        path,
        [
            user_prompt("tarefa um"),
            assistant("req_1", usage=usage_block(input_tokens=5, output_tokens=45)),
            assistant("req_2", usage=usage_block(input_tokens=5, output_tokens=45)),
            user_prompt("tarefa dois"),
            assistant("req_3", usage=usage_block(input_tokens=10, output_tokens=90)),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert [task.usage.new_tokens for task in session.tasks] == [100, 100]
    assert sum(task.usage.new_tokens for task in session.tasks) == session.usage.new_tokens


def test_slash_command_wrapper_does_not_open_task(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s4.jsonl"
    write_transcript(
        path,
        [
            user_prompt("tarefa real"),
            assistant("req_1", usage=usage_block(output_tokens=100)),
            user_prompt("<command-name>/model</command-name>"),
            assistant("req_2", usage=usage_block(output_tokens=50)),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert len(session.tasks) == 1
    assert session.tasks[0].api_calls == 2


def test_cache_read_excluded_from_new_tokens_but_kept_apart(
    parser: TranscriptParser, tmp_path: Path
) -> None:
    path = tmp_path / "s5.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant(
                "req_1",
                usage=usage_block(
                    input_tokens=10,
                    output_tokens=40,
                    cache_write_5m=50,
                    cache_read=100_000,
                ),
            ),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.usage.new_tokens == 100
    assert session.usage.cache_read_tokens == 100_000
    assert session.usage.total_input_tokens == 100_060


def test_cache_ttl_split_is_preserved(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s6.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant(
                "req_1",
                usage=usage_block(cache_write_5m=1_000, cache_write_1h=2_000, output_tokens=0),
            ),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.usage.cache_write_5m_tokens == 1_000
    assert session.usage.cache_write_1h_tokens == 2_000


def test_inconsistent_cache_split_falls_back_to_5m(
    parser: TranscriptParser, tmp_path: Path
) -> None:
    path = tmp_path / "s7.jsonl"
    broken = usage_block(output_tokens=0)
    broken["cache_creation_input_tokens"] = 500
    broken["cache_creation"] = {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}
    write_transcript(path, [user_prompt("oi"), assistant("req_1", usage=broken)])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.usage.cache_write_5m_tokens == 500
    assert session.usage.cache_write_1h_tokens == 0


def test_peak_context_uses_largest_prompt_seen(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s8.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant("req_1", usage=usage_block(cache_read=50_000, output_tokens=10)),
            assistant("req_2", usage=usage_block(cache_read=120_000, output_tokens=10)),
            assistant("req_3", usage=usage_block(cache_read=90_000, output_tokens=10)),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.peak_context_tokens == 120_010
    assert len(session.context_timeline) == 3


def test_tools_and_models_are_tallied(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s9.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant("req_1", tools=("Bash", "Read"), model="claude-opus-5"),
            assistant("req_2", tools=("Bash",), model="claude-sonnet-5"),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.tools_used == {"Bash": 2, "Read": 1}
    assert session.models_used == {"claude-opus-5": 1, "claude-sonnet-5": 1}
    assert session.efforts_used == {"high": 2}


def test_ai_title_and_turn_duration_are_captured(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s10.jsonl"
    write_transcript(
        path,
        [
            {"type": "ai-title", "aiTitle": "Refatorar parser", "sessionId": "s10"},
            user_prompt("oi"),
            assistant("req_1"),
            {
                "type": "system",
                "subtype": "turn_duration",
                "durationMs": 42_000,
                "timestamp": "2026-08-18T12:01:00.000Z",
            },
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.title == "Refatorar parser"
    assert session.total_turn_duration_ms == 42_000
    assert session.tasks[0].duration_seconds == pytest.approx(42.0)


def test_sidechain_calls_are_counted_separately(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s11.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant("req_1"),
            assistant("req_2", is_sidechain=True),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.api_calls == 2
    assert session.sidechain_calls == 1


def test_corrupted_lines_are_skipped(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s12.jsonl"
    path.write_text(
        "\n".join(
            [
                "{ not json",
                '{"type": "user", "message": {"role": "user", "content": "oi"}}',
                "",
                '{"type": "assistant", "requestId": "req_1", "message": '
                '{"model": "claude-opus-5", "usage": {"output_tokens": 10}}}',
            ]
        ),
        encoding="utf-8",
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.api_calls == 1
    assert session.usage.output_tokens == 10


def test_empty_transcript_returns_none(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")
    assert parser.parse(path, "-home-tester-project") is None


def test_unknown_model_is_flagged(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s13.jsonl"
    write_transcript(path, [user_prompt("oi"), assistant("req_1", model="claude-zeta-9")])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.unknown_pricing_models == {"claude-zeta-9"}


def test_cwd_overrides_decoded_slug(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s14.jsonl"
    write_transcript(path, [user_prompt("oi"), assistant("req_1")])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.project_path == "/home/tester/project"


@pytest.mark.parametrize(
    ("slug", "expected"),
    [
        ("-home-ubuntu", "/home/ubuntu"),
        ("-home-ubuntu-myfiles-app", "/home/ubuntu/myfiles/app"),
        ("plain-name", "plain-name"),
    ],
)
def test_decode_project_slug(slug: str, expected: str) -> None:
    assert decode_project_slug(slug) == expected


def test_is_user_prompt_rejects_meta_and_sidechain() -> None:
    assert is_user_prompt(user_prompt("oi")) is True
    assert is_user_prompt({**user_prompt("oi"), "isMeta": True}) is False
    assert is_user_prompt({**user_prompt("oi"), "isSidechain": True}) is False
    assert is_user_prompt(tool_result()) is False


def test_cost_uses_intro_price_for_sonnet_5(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "s15.jsonl"
    write_transcript(
        path,
        [
            user_prompt("oi"),
            assistant(
                "req_1",
                model="claude-sonnet-5",
                usage=usage_block(input_tokens=1_000_000, output_tokens=0),
            ),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.cost.input_usd == pytest.approx(2.0)


def test_task_size_bytes_sums_to_file_size(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "sizes.jsonl"
    write_transcript(
        path,
        [
            user_prompt("tarefa um"),
            assistant("req_1"),
            tool_result(),
            assistant("req_2"),
            user_prompt("tarefa dois"),
            assistant("req_3"),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert all(task.size_bytes > 0 for task in session.tasks)
    # sem linhas de cabecalho, a soma das tasks e o arquivo inteiro
    assert sum(task.size_bytes for task in session.tasks) == path.stat().st_size


def test_header_lines_do_not_belong_to_any_task(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "header.jsonl"
    write_transcript(
        path,
        [
            {"type": "ai-title", "aiTitle": "Titulo", "sessionId": "header"},
            user_prompt("unica tarefa"),
            assistant("req_1"),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert sum(task.size_bytes for task in session.tasks) < path.stat().st_size


def test_task_size_matches_what_deleting_it_frees(parser: TranscriptParser, tmp_path: Path) -> None:
    from claude_cockpit.domain.entities import Account
    from claude_cockpit.infrastructure.transcript_writer import FileSystemTranscriptWriter

    projects = tmp_path / "data" / "projects" / "-home-tester-project"
    projects.mkdir(parents=True)
    path = projects / "sized.jsonl"
    write_transcript(
        path,
        [
            user_prompt("tarefa um"),
            assistant("req_1"),
            user_prompt("tarefa dois"),
            assistant("req_2"),
            assistant("req_3"),
        ],
    )
    before = parser.parse(path, "-home-tester-project")
    assert before is not None
    expected = before.tasks[1].size_bytes

    writer = FileSystemTranscriptWriter(tmp_path / "trash", allow_delete=True)
    outcome = writer.delete_task(
        Account(id="acc", label="t", data_dir=str(tmp_path / "data")), "sized", 2
    )

    assert outcome.bytes_freed == expected


def test_project_path_uses_first_cwd_not_last(parser: TranscriptParser, tmp_path: Path) -> None:
    """Um `cd` durante a sessao nao pode mudar o projeto dela."""
    path = tmp_path / "moved.jsonl"
    start = user_prompt("comeca aqui")
    later = {**assistant("req_1"), "cwd": "/home/tester/project/backend"}
    latest = {**assistant("req_2"), "cwd": "/home/tester/.claude/projects"}
    write_transcript(path, [start, later, latest])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.project_path == "/home/tester/project"
    assert session.working_dirs == [
        "/home/tester/project",
        "/home/tester/project/backend",
        "/home/tester/.claude/projects",
    ]


def test_project_path_falls_back_to_slug_without_cwd(
    parser: TranscriptParser, tmp_path: Path
) -> None:
    path = tmp_path / "nocwd.jsonl"
    entry = assistant("req_1")
    del entry["cwd"]
    write_transcript(path, [entry])

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.project_path == "/home/tester/project"
    assert session.working_dirs == []


def test_session_without_api_calls_is_kept(parser: TranscriptParser, tmp_path: Path) -> None:
    """Sessao aberta e interrompida ocupa disco e aparece no --resume."""
    path = tmp_path / "interrompida.jsonl"
    write_transcript(
        path,
        [
            {"type": "mode", "mode": "normal", "sessionId": "interrompida"},
            user_prompt("comecei e parei"),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.api_calls == 0
    assert session.usage.new_tokens == 0
    assert session.cost.total_usd == 0.0
    assert session.user_prompts == 1


def test_session_with_only_metadata_is_kept(parser: TranscriptParser, tmp_path: Path) -> None:
    path = tmp_path / "somemeta.jsonl"
    write_transcript(
        path,
        [
            {"type": "mode", "mode": "normal", "sessionId": "somemeta"},
            {"type": "last-prompt", "leafUuid": "x", "sessionId": "somemeta"},
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.api_calls == 0
    assert session.tasks == []


def test_task_counts_calls_per_model(parser: TranscriptParser, tmp_path: Path) -> None:
    """Task que troca de modelo no meio registra a contagem de cada um."""
    path = tmp_path / "modelos.jsonl"
    write_transcript(
        path,
        [
            user_prompt("tarefa mista"),
            assistant("req_1", model="claude-opus-5"),
            assistant("req_2", model="claude-opus-5"),
            assistant("req_3", model="claude-sonnet-5"),
            user_prompt("tarefa simples"),
            assistant("req_4", model="claude-haiku-4-5"),
        ],
    )

    session = parser.parse(path, "-home-tester-project")

    assert session is not None
    assert session.tasks[0].models_used == {"claude-opus-5": 2, "claude-sonnet-5": 1}
    assert session.tasks[1].models_used == {"claude-haiku-4-5": 1}
