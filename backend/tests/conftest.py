"""Fixtures compartilhadas: transcripts sinteticos e conta de teste."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

BASE_TIME = "2026-08-18T12:00:00.000Z"


def usage_block(
    *,
    input_tokens: int = 10,
    output_tokens: int = 100,
    cache_write_5m: int = 0,
    cache_write_1h: int = 0,
    cache_read: int = 0,
    thinking: int = 0,
) -> dict[str, object]:
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_creation_input_tokens": cache_write_5m + cache_write_1h,
        "cache_read_input_tokens": cache_read,
        "cache_creation": {
            "ephemeral_5m_input_tokens": cache_write_5m,
            "ephemeral_1h_input_tokens": cache_write_1h,
        },
        "output_tokens_details": {"thinking_tokens": thinking},
    }


def user_prompt(text: str, *, timestamp: str = BASE_TIME) -> dict[str, object]:
    return {
        "type": "user",
        "isSidechain": False,
        "timestamp": timestamp,
        "cwd": "/home/tester/project",
        "gitBranch": "main",
        "version": "2.1.234",
        "message": {"role": "user", "content": text},
    }


def tool_result(tool_use_id: str = "toolu_1") -> dict[str, object]:
    return {
        "type": "user",
        "isSidechain": False,
        "timestamp": BASE_TIME,
        "message": {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": tool_use_id, "content": "ok"}],
        },
    }


def assistant(
    request_id: str,
    *,
    model: str = "claude-sonnet-5",
    usage: dict[str, object] | None = None,
    tools: tuple[str, ...] = (),
    timestamp: str = BASE_TIME,
    effort: str = "high",
    is_sidechain: bool = False,
) -> dict[str, object]:
    content: list[dict[str, object]] = [{"type": "text", "text": "resposta"}]
    for index, tool in enumerate(tools):
        content.append({"type": "tool_use", "id": f"toolu_{index}", "name": tool, "input": {}})
    return {
        "type": "assistant",
        "requestId": request_id,
        "isSidechain": is_sidechain,
        "timestamp": timestamp,
        "effort": effort,
        "cwd": "/home/tester/project",
        "gitBranch": "main",
        "version": "2.1.234",
        "message": {
            "role": "assistant",
            "model": model,
            "stop_reason": "end_turn",
            "content": content,
            "usage": usage or usage_block(),
        },
    }


def write_transcript(path: Path, entries: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry) + "\n")


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """Diretorio de dados no formato do Claude Code."""
    root = tmp_path / "claude-data"
    projects = root / "projects" / "-home-tester-project"
    projects.mkdir(parents=True)
    (root / ".claude.json").write_text(
        json.dumps(
            {
                "oauthAccount": {
                    "accountUuid": "acc-uuid",
                    "emailAddress": "tester@example.com",
                    "organizationUuid": "org-uuid",
                    "displayName": "Tester",
                    "seatTier": "team_standard",
                    "billingType": "stripe_subscription",
                }
            }
        ),
        encoding="utf-8",
    )
    return root


@pytest.fixture
def projects_dir(data_dir: Path) -> Path:
    return data_dir / "projects" / "-home-tester-project"


@pytest.fixture(autouse=True)
def _clear_dependency_cache() -> Iterator[None]:
    from claude_cockpit.web.deps import reset_dependencies

    reset_dependencies()
    yield
    reset_dependencies()
