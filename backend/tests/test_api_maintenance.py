"""Testes HTTP de exclusao e lixeira."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import claude_cockpit.settings as settings_module
from claude_cockpit.settings import Settings
from claude_cockpit.web.app import create_app
from claude_cockpit.web.deps import reset_dependencies
from conftest import assistant, usage_block, user_prompt, write_transcript


def _seed(projects_dir: Path) -> None:
    write_transcript(
        projects_dir / "sess-1.jsonl",
        [
            {"type": "ai-title", "aiTitle": "Primeira sessao", "sessionId": "sess-1"},
            user_prompt("tarefa um"),
            assistant("req_1", usage=usage_block(output_tokens=100)),
            user_prompt("tarefa dois"),
            assistant("req_2", usage=usage_block(output_tokens=200)),
        ],
    )


def _client(data_dir: Path, tmp_path: Path, *, allow_delete: bool) -> TestClient:
    settings = Settings(
        auto_detect_dirs=str(data_dir),
        accounts_file=str(tmp_path / "accounts.json"),
        trash_dir=str(tmp_path / "trash"),
        allow_delete=allow_delete,
    )
    settings_module._cached = settings
    reset_dependencies()
    return TestClient(create_app(settings))


@pytest.fixture
def enabled(data_dir: Path, projects_dir: Path, tmp_path: Path) -> Iterator[TestClient]:
    _seed(projects_dir)
    with _client(data_dir, tmp_path, allow_delete=True) as client:
        yield client
    settings_module._cached = settings_module._MISSING
    reset_dependencies()


@pytest.fixture
def disabled(data_dir: Path, projects_dir: Path, tmp_path: Path) -> Iterator[TestClient]:
    _seed(projects_dir)
    with _client(data_dir, tmp_path, allow_delete=False) as client:
        yield client
    settings_module._cached = settings_module._MISSING
    reset_dependencies()


def _account_id(client: TestClient) -> str:
    return str(client.get("/api/v1/accounts").json()[0]["id"])


# --- guarda de configuracao ------------------------------------------------
def test_delete_session_forbidden_when_disabled(disabled: TestClient) -> None:
    account_id = _account_id(disabled)
    response = disabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1")

    assert response.status_code == 403
    body = response.json()
    assert body["title"] == "Delete disabled"
    assert "COCKPIT_ALLOW_DELETE" in body["detail"]


def test_delete_task_forbidden_when_disabled(disabled: TestClient) -> None:
    account_id = _account_id(disabled)
    response = disabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1/tasks/1")
    assert response.status_code == 403


def test_trash_reports_disabled_flag(disabled: TestClient) -> None:
    body = disabled.get("/api/v1/trash").json()
    assert body["delete_enabled"] is False
    assert body["items"] == []
    assert body["total_bytes"] == 0


# --- exclusao de sessao ----------------------------------------------------
def test_delete_session_moves_to_trash_and_disappears_from_listing(
    enabled: TestClient, projects_dir: Path
) -> None:
    account_id = _account_id(enabled)
    assert len(enabled.get(f"/api/v1/accounts/{account_id}/sessions").json()) == 1

    response = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1")

    assert response.status_code == 200
    body = response.json()
    assert body["moved_to_trash"] is True
    assert body["bytes_freed"] > 0
    assert body["resume_broken"] is False

    assert not (projects_dir / "sess-1.jsonl").exists()
    assert enabled.get(f"/api/v1/accounts/{account_id}/sessions").json() == []

    trash = enabled.get("/api/v1/trash").json()
    assert trash["delete_enabled"] is True
    assert len(trash["items"]) == 1
    assert trash["items"][0]["session_id"] == "sess-1"
    assert trash["total_bytes"] == body["bytes_freed"]


def test_hard_delete_leaves_trash_empty(enabled: TestClient) -> None:
    account_id = _account_id(enabled)
    response = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1?hard=true")

    assert response.status_code == 200
    assert response.json()["moved_to_trash"] is False
    assert enabled.get("/api/v1/trash").json()["items"] == []


def test_delete_unknown_session_returns_problem_details(enabled: TestClient) -> None:
    account_id = _account_id(enabled)
    response = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/nao-existe")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Session not found"


def test_delete_on_unknown_account_returns_404(enabled: TestClient) -> None:
    response = enabled.delete("/api/v1/accounts/fantasma/sessions/sess-1")
    assert response.status_code == 404
    assert response.json()["title"] == "Account not found"


# --- exclusao de task ------------------------------------------------------
def test_delete_task_updates_session_and_warns_about_resume(enabled: TestClient) -> None:
    account_id = _account_id(enabled)

    response = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1/tasks/1")

    assert response.status_code == 200
    body = response.json()
    assert body["resume_broken"] is True
    assert body["removed_lines"] == 2
    assert body["trash_id"] is not None

    detail = enabled.get(f"/api/v1/accounts/{account_id}/sessions/sess-1").json()
    assert [task["prompt_preview"] for task in detail["tasks"]] == ["tarefa dois"]
    assert detail["usage"]["output_tokens"] == 200
    assert detail["title"] == "Primeira sessao"


def test_delete_task_out_of_range_returns_404(enabled: TestClient) -> None:
    account_id = _account_id(enabled)
    response = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1/tasks/9")

    assert response.status_code == 404
    assert response.json()["title"] == "Task not found"


# --- lixeira ---------------------------------------------------------------
def test_restore_brings_session_back(enabled: TestClient) -> None:
    account_id = _account_id(enabled)
    trash_id = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1").json()["trash_id"]

    response = enabled.post(f"/api/v1/trash/{trash_id}/restore")

    assert response.status_code == 200
    assert response.json()["session_id"] == "sess-1"
    assert len(enabled.get(f"/api/v1/accounts/{account_id}/sessions").json()) == 1
    assert enabled.get("/api/v1/trash").json()["items"] == []


def test_purge_item_and_purge_all(enabled: TestClient, projects_dir: Path) -> None:
    account_id = _account_id(enabled)
    write_transcript(
        projects_dir / "sess-2.jsonl",
        [user_prompt("outra"), assistant("req_9", usage=usage_block(output_tokens=10))],
    )
    first = enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-1").json()
    enabled.delete(f"/api/v1/accounts/{account_id}/sessions/sess-2")
    assert len(enabled.get("/api/v1/trash").json()["items"]) == 2

    single = enabled.delete(f"/api/v1/trash/{first['trash_id']}")
    assert single.status_code == 200
    assert single.json()["bytes_freed"] == first["bytes_freed"]
    assert len(enabled.get("/api/v1/trash").json()["items"]) == 1

    everything = enabled.delete("/api/v1/trash")
    assert everything.status_code == 200
    assert everything.json()["bytes_freed"] > 0
    assert enabled.get("/api/v1/trash").json()["items"] == []


def test_restore_unknown_item_returns_404(enabled: TestClient) -> None:
    response = enabled.post("/api/v1/trash/nao-existe/restore")
    assert response.status_code == 404
    assert response.json()["title"] == "Trash item not found"


def test_session_listing_exposes_size_in_bytes(enabled: TestClient) -> None:
    account_id = _account_id(enabled)
    listing = enabled.get(f"/api/v1/accounts/{account_id}/sessions").json()
    assert listing[0]["size_bytes"] > 0
