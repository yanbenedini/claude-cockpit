"""Testes da borda HTTP com dados reais em disco temporario."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from claude_cockpit.settings import Settings
from claude_cockpit.web.app import create_app
from claude_cockpit.web.deps import reset_dependencies
from conftest import assistant, usage_block, user_prompt, write_transcript


@pytest.fixture
def client(data_dir: Path, projects_dir: Path, tmp_path: Path) -> Iterator[TestClient]:
    write_transcript(
        projects_dir / "sess-1.jsonl",
        [
            {"type": "ai-title", "aiTitle": "Primeira sessao", "sessionId": "sess-1"},
            user_prompt("tarefa um"),
            assistant("req_1", tools=("Bash",), usage=usage_block(output_tokens=100)),
            assistant("req_2", usage=usage_block(output_tokens=200)),
            user_prompt("tarefa dois"),
            assistant("req_3", model="claude-opus-5", usage=usage_block(output_tokens=300)),
        ],
    )
    settings = Settings(
        auto_detect_dirs=str(data_dir),
        accounts_file=str(tmp_path / "accounts.json"),
        cors_origins="http://localhost:5173",
    )
    import claude_cockpit.settings as settings_module

    settings_module._cached = settings
    reset_dependencies()
    with TestClient(create_app(settings)) as test_client:
        yield test_client
    settings_module._cached = settings_module._MISSING
    reset_dependencies()


def _account_id(client: TestClient) -> str:
    response = client.get("/api/v1/accounts")
    assert response.status_code == 200
    accounts = response.json()
    assert accounts
    return str(accounts[0]["id"])


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_auto_detected_account_exposes_identity(client: TestClient) -> None:
    account = client.get("/api/v1/accounts").json()[0]
    assert account["email"] == "tester@example.com"
    assert account["display_name"] == "Tester"
    assert account["seat_tier"] == "team_standard"
    assert account["is_auto_detected"] is True
    assert account["available"] is True


def test_overview_totals(client: TestClient) -> None:
    account_id = _account_id(client)
    body = client.get(f"/api/v1/accounts/{account_id}/overview").json()

    assert body["sessions"] == 1
    assert body["api_calls"] == 3
    assert body["tasks"] == 2
    assert body["usage"]["output_tokens"] == 600
    assert body["cost"]["total_usd"] > 0
    assert len(body["by_model"]) == 2
    assert body["by_tool"][0]["tool"] == "Bash"


def test_sessions_listing_and_search(client: TestClient) -> None:
    account_id = _account_id(client)

    listing = client.get(f"/api/v1/accounts/{account_id}/sessions").json()
    assert len(listing) == 1
    assert listing[0]["title"] == "Primeira sessao"
    assert listing[0]["tasks"] == 2

    found = client.get(f"/api/v1/accounts/{account_id}/sessions", params={"search": "tarefa dois"})
    assert len(found.json()) == 1

    missing = client.get(
        f"/api/v1/accounts/{account_id}/sessions", params={"search": "inexistente"}
    )
    assert missing.json() == []


def test_session_detail_has_tasks_and_timeline(client: TestClient) -> None:
    account_id = _account_id(client)
    body = client.get(f"/api/v1/accounts/{account_id}/sessions/sess-1").json()

    assert body["session_id"] == "sess-1"
    assert len(body["tasks"]) == 2
    assert body["tasks"][0]["api_calls"] == 2
    assert len(body["context_timeline"]) == 3
    assert body["usage"]["new_tokens"] == sum(task["usage"]["new_tokens"] for task in body["tasks"])


def test_lists_installed_plugins(client: TestClient, data_dir: Path) -> None:
    plugins_dir = data_dir / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    (plugins_dir / "installed_plugins.json").write_text(
        json.dumps(
            {
                "version": 2,
                "plugins": {
                    "superpowers@claude-plugins-official": [
                        {
                            "scope": "user",
                            "installPath": str(data_dir / "plugins/cache/superpowers"),
                            "version": "6.3.0",
                            "installedAt": "2026-08-14T11:33:12.204Z",
                        }
                    ]
                },
            }
        ),
        encoding="utf-8",
    )
    (data_dir / "settings.json").write_text(
        json.dumps({"enabledPlugins": {"superpowers@claude-plugins-official": True}}),
        encoding="utf-8",
    )

    account_id = _account_id(client)
    body = client.get(f"/api/v1/accounts/{account_id}/plugins").json()

    assert len(body) == 1
    assert body[0]["name"] == "superpowers"
    assert body[0]["marketplace"] == "claude-plugins-official"
    assert body[0]["enabled"] is True


def test_unknown_account_returns_problem_details(client: TestClient) -> None:
    response = client.get("/api/v1/accounts/does-not-exist/overview")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Account not found"
    assert body["status"] == 404


def test_unknown_session_returns_problem_details(client: TestClient) -> None:
    account_id = _account_id(client)
    response = client.get(f"/api/v1/accounts/{account_id}/sessions/nope")
    assert response.status_code == 404
    assert response.json()["title"] == "Session not found"


def test_register_account_rejects_directory_without_projects(
    client: TestClient, tmp_path: Path
) -> None:
    empty = tmp_path / "not-claude"
    empty.mkdir()
    response = client.post("/api/v1/accounts", json={"data_dir": str(empty)})
    assert response.status_code == 422
    assert response.json()["title"] == "Invalid Claude data directory"


def test_register_rename_and_remove_account(
    client: TestClient, data_dir: Path, tmp_path: Path
) -> None:
    second = tmp_path / "second-account"
    (second / "projects" / "-tmp-x").mkdir(parents=True)
    (second / ".claude.json").write_text(
        '{"oauthAccount": {"emailAddress": "other@example.com"}}', encoding="utf-8"
    )

    created = client.post("/api/v1/accounts", json={"data_dir": str(second), "label": "Pessoal"})
    assert created.status_code == 201
    account_id = created.json()["id"]
    assert created.json()["label"] == "Pessoal"

    assert len(client.get("/api/v1/accounts").json()) == 2

    renamed = client.patch(f"/api/v1/accounts/{account_id}", json={"label": "Conta Pessoal"})
    assert renamed.status_code == 200
    assert renamed.json()["label"] == "Conta Pessoal"

    assert client.delete(f"/api/v1/accounts/{account_id}").status_code == 204
    assert len(client.get("/api/v1/accounts").json()) == 1

    assert client.delete(f"/api/v1/accounts/{account_id}").status_code == 404


def test_pricing_endpoint_lists_models_and_multipliers(client: TestClient) -> None:
    body = client.get("/api/v1/pricing").json()
    assert body["cache_read_multiplier"] == 0.1
    assert body["cache_write_1h_multiplier"] == 2.0
    models = {item["model"]: item for item in body["models"]}
    assert models["claude-opus-5"]["input_per_mtok"] == 5.0
    assert models["claude-haiku-4-5"]["context_window"] == 200_000
