"""Testes de exclusao de sessao/task e da lixeira."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claude_cockpit.domain.entities import Account
from claude_cockpit.infrastructure.transcript_reader import TranscriptParser
from claude_cockpit.infrastructure.transcript_writer import (
    DeleteNotAllowedError,
    FileSystemTranscriptWriter,
    TaskNotFoundError,
    TranscriptNotFoundError,
    TrashItemNotFoundError,
)
from conftest import assistant, tool_result, usage_block, user_prompt, write_transcript


def _account(data_dir: Path) -> Account:
    return Account(id="acc", label="Teste", data_dir=str(data_dir))


def _writer(tmp_path: Path, *, allow: bool = True) -> FileSystemTranscriptWriter:
    return FileSystemTranscriptWriter(tmp_path / "trash", allow_delete=allow)


def _three_task_transcript(projects_dir: Path, name: str = "sess.jsonl") -> Path:
    path = projects_dir / name
    write_transcript(
        path,
        [
            {"type": "ai-title", "aiTitle": "Sessao de teste", "sessionId": "sess"},
            user_prompt("tarefa um"),
            assistant("req_1", usage=usage_block(output_tokens=100)),
            tool_result(),
            assistant("req_2", usage=usage_block(output_tokens=200)),
            user_prompt("tarefa dois"),
            assistant("req_3", usage=usage_block(output_tokens=300)),
            user_prompt("tarefa tres"),
            assistant("req_4", usage=usage_block(output_tokens=400)),
        ],
    )
    return path


# --- permissao -------------------------------------------------------------
def test_delete_is_refused_when_disabled(data_dir: Path, projects_dir: Path) -> None:
    _three_task_transcript(projects_dir)
    writer = _writer(data_dir, allow=False)

    with pytest.raises(DeleteNotAllowedError):
        writer.delete_session(_account(data_dir), "sess")
    with pytest.raises(DeleteNotAllowedError):
        writer.delete_task(_account(data_dir), "sess", 1)
    with pytest.raises(DeleteNotAllowedError):
        writer.purge()


def test_disabled_writer_still_reports_flag(data_dir: Path) -> None:
    assert _writer(data_dir, allow=False).allow_delete is False
    assert _writer(data_dir).allow_delete is True


# --- exclusao de sessao ----------------------------------------------------
def test_soft_delete_moves_transcript_to_trash(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)
    size = path.stat().st_size
    writer = _writer(data_dir)

    outcome = writer.delete_session(_account(data_dir), "sess")

    assert not path.exists()
    assert outcome.moved_to_trash is True
    assert outcome.bytes_freed == size
    assert outcome.trash_id is not None

    trash = writer.list_trash()
    assert len(trash) == 1
    assert trash[0].session_id == "sess"
    assert trash[0].reason == "session_deleted"
    assert trash[0].size_bytes == size


def test_hard_delete_skips_trash(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)
    writer = _writer(data_dir)

    outcome = writer.delete_session(_account(data_dir), "sess", hard=True)

    assert not path.exists()
    assert outcome.moved_to_trash is False
    assert outcome.trash_id is None
    assert writer.list_trash() == []


def test_delete_unknown_session_raises(data_dir: Path) -> None:
    with pytest.raises(TranscriptNotFoundError):
        _writer(data_dir).delete_session(_account(data_dir), "nao-existe")


@pytest.mark.parametrize("evil", ["../../etc/passwd", "..", "sub/dir", "a\\b"])
def test_session_id_cannot_escape_projects_dir(data_dir: Path, evil: str) -> None:
    with pytest.raises(TranscriptNotFoundError):
        _writer(data_dir).delete_session(_account(data_dir), evil)


# --- exclusao de task ------------------------------------------------------
def test_delete_task_removes_only_that_block(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)
    writer = _writer(data_dir)

    outcome = writer.delete_task(_account(data_dir), "sess", 2)

    assert outcome.resume_broken is True
    assert outcome.removed_lines == 2  # prompt + 1 resposta
    assert outcome.bytes_freed > 0

    session = TranscriptParser().parse(path, "-home-tester-project")
    assert session is not None
    assert [task.prompt_preview for task in session.tasks] == ["tarefa um", "tarefa tres"]
    assert session.api_calls == 3
    assert session.usage.output_tokens == 700  # 100 + 200 + 400


def test_delete_first_task_keeps_header_lines(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)

    _writer(data_dir).delete_task(_account(data_dir), "sess", 1)

    session = TranscriptParser().parse(path, "-home-tester-project")
    assert session is not None
    assert session.title == "Sessao de teste"  # ai-title preservado
    assert [task.prompt_preview for task in session.tasks] == ["tarefa dois", "tarefa tres"]


def test_delete_last_task_truncates_tail(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)

    _writer(data_dir).delete_task(_account(data_dir), "sess", 3)

    session = TranscriptParser().parse(path, "-home-tester-project")
    assert session is not None
    assert [task.prompt_preview for task in session.tasks] == ["tarefa um", "tarefa dois"]


def test_delete_task_backs_up_full_transcript_first(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)
    original = path.read_text(encoding="utf-8")
    writer = _writer(data_dir)

    outcome = writer.delete_task(_account(data_dir), "sess", 2)

    assert outcome.trash_id is not None
    backup = data_dir / "trash" / f"{outcome.trash_id}.jsonl"
    assert backup.read_text(encoding="utf-8") == original
    assert writer.list_trash()[0].reason == "task_deleted"


def test_remaining_lines_are_still_valid_json(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)

    _writer(data_dir).delete_task(_account(data_dir), "sess", 2)

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            json.loads(line)


@pytest.mark.parametrize("index", [0, -1, 4, 99])
def test_invalid_task_index_raises(data_dir: Path, projects_dir: Path, index: int) -> None:
    _three_task_transcript(projects_dir)
    with pytest.raises(TaskNotFoundError):
        _writer(data_dir).delete_task(_account(data_dir), "sess", index)


# --- lixeira ---------------------------------------------------------------
def test_restore_puts_transcript_back(data_dir: Path, projects_dir: Path) -> None:
    path = _three_task_transcript(projects_dir)
    original = path.read_text(encoding="utf-8")
    writer = _writer(data_dir)
    outcome = writer.delete_session(_account(data_dir), "sess")
    assert outcome.trash_id is not None

    restored = writer.restore(outcome.trash_id)

    assert path.exists()
    assert path.read_text(encoding="utf-8") == original
    assert restored.session_id == "sess"
    assert writer.list_trash() == []


def test_restore_unknown_item_raises(data_dir: Path) -> None:
    with pytest.raises(TrashItemNotFoundError):
        _writer(data_dir).restore("nao-existe")


def test_purge_single_item_frees_bytes(data_dir: Path, projects_dir: Path) -> None:
    _three_task_transcript(projects_dir)
    writer = _writer(data_dir)
    outcome = writer.delete_session(_account(data_dir), "sess")
    assert outcome.trash_id is not None

    freed = writer.purge(outcome.trash_id)

    assert freed == outcome.bytes_freed
    assert writer.list_trash() == []


def test_purge_all_empties_trash(data_dir: Path, projects_dir: Path) -> None:
    _three_task_transcript(projects_dir, "one.jsonl")
    _three_task_transcript(projects_dir, "two.jsonl")
    writer = _writer(data_dir)
    writer.delete_session(_account(data_dir), "one")
    writer.delete_session(_account(data_dir), "two")
    assert len(writer.list_trash()) == 2
    total = writer.trash_size_bytes()

    freed = writer.purge()

    assert freed == total
    assert writer.list_trash() == []


def test_purge_unknown_item_raises(data_dir: Path) -> None:
    with pytest.raises(TrashItemNotFoundError):
        _writer(data_dir).purge("nao-existe")


def test_trash_is_listed_newest_first(data_dir: Path, projects_dir: Path) -> None:
    _three_task_transcript(projects_dir, "old.jsonl")
    _three_task_transcript(projects_dir, "new.jsonl")
    writer = _writer(data_dir)
    writer.delete_session(_account(data_dir), "old")
    writer.delete_session(_account(data_dir), "new")

    assert [item.session_id for item in writer.list_trash()] == ["new", "old"]


def test_corrupted_metadata_is_ignored(data_dir: Path, projects_dir: Path) -> None:
    _three_task_transcript(projects_dir)
    writer = _writer(data_dir)
    writer.delete_session(_account(data_dir), "sess")
    (data_dir / "trash" / "quebrado.meta.json").write_text("{ nao json", encoding="utf-8")

    assert len(writer.list_trash()) == 1
