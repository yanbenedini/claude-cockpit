"""Testes do modo container: backend servindo o build do frontend."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import claude_cockpit.web.app as app_module
from claude_cockpit.settings import Settings
from claude_cockpit.web.app import create_app
from claude_cockpit.web.deps import reset_dependencies


@pytest.fixture
def static_client(
    tmp_path: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """Cria um diretorio static/ falso e aponta o app para ele."""
    package_root = tmp_path / "claude_cockpit"
    static_dir = package_root / "static"
    (static_dir / "assets").mkdir(parents=True)
    (static_dir / "index.html").write_text(
        "<!doctype html><title>Cockpit</title>", encoding="utf-8"
    )
    (static_dir / "assets" / "index.js").write_text("console.log('ok')", encoding="utf-8")
    (static_dir / "favicon.svg").write_text("<svg/>", encoding="utf-8")

    fake_module_file = package_root / "web" / "app.py"
    fake_module_file.parent.mkdir(parents=True, exist_ok=True)
    fake_module_file.touch()
    monkeypatch.setattr(app_module, "__file__", str(fake_module_file))

    settings = Settings(
        auto_detect_dirs=str(data_dir),
        accounts_file=str(tmp_path / "accounts.json"),
    )
    reset_dependencies()
    with TestClient(create_app(settings)) as client:
        yield client
    reset_dependencies()


def test_root_serves_index(static_client: TestClient) -> None:
    response = static_client.get("/")
    assert response.status_code == 200
    assert "Cockpit" in response.text


def test_unknown_route_falls_back_to_index(static_client: TestClient) -> None:
    response = static_client.get("/sessions/qualquer-id")
    assert response.status_code == 200
    assert "Cockpit" in response.text


def test_existing_file_is_served_directly(static_client: TestClient) -> None:
    assert static_client.get("/favicon.svg").status_code == 200
    assert static_client.get("/assets/index.js").status_code == 200


def test_api_still_answers_with_static_mounted(static_client: TestClient) -> None:
    assert static_client.get("/health").json() == {"status": "ok"}
    assert static_client.get("/api/v1/accounts").status_code == 200
