"""Testes do logging estruturado."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

import pytest
import structlog

from claude_cockpit.logging_config import configure_logging


@pytest.fixture(autouse=True)
def _restore_logging() -> Iterator[None]:
    yield
    logging.getLogger().handlers = []
    structlog.reset_defaults()


def test_structlog_emits_json_with_required_fields(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    structlog.get_logger("test").info("account_registered", account_id="abc")

    line = capsys.readouterr().out.strip().splitlines()[-1]
    payload = json.loads(line)

    assert payload["message"] == "account_registered"
    assert payload["level"] == "info"
    assert payload["account_id"] == "abc"
    assert "timestamp" in payload


def test_stdlib_logs_are_also_json(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    logging.getLogger("uvicorn.access").warning("GET /health 200")

    line = capsys.readouterr().out.strip().splitlines()[-1]
    payload = json.loads(line)

    assert payload["message"] == "GET /health 200"
    assert payload["level"] == "warning"
    assert "timestamp" in payload


def test_level_filter_suppresses_debug(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("WARNING")
    logging.getLogger("uvicorn").info("nao deve aparecer")

    assert capsys.readouterr().out.strip() == ""
