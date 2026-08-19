"""Descoberta de identidade de uma conta a partir do diretorio de dados.

Nao existe API publica que devolva o uso de uma conta Claude.ai. O historico real
fica em disco: ``<data_dir>/projects/**/*.jsonl`` e o arquivo de configuracao
``.claude.json`` (ou ``<data_dir>/.claude.json``), que carrega ``oauthAccount``
com email, organizacao e plano. Por isso uma "conta" no dashboard e um diretorio
de dados do Claude Code.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import structlog

from claude_cockpit.domain.entities import Account
from claude_cockpit.types import JsonObject

logger = structlog.get_logger(__name__)

PROJECTS_DIRNAME = "projects"
CONFIG_FILENAME = ".claude.json"


def account_id_for(data_dir: Path) -> str:
    """Identificador estavel e curto derivado do caminho."""
    digest = hashlib.sha256(str(data_dir).encode("utf-8")).hexdigest()
    return digest[:16]


def _read_config(data_dir: Path) -> JsonObject | None:
    """Procura o ``.claude.json`` dentro e ao lado do diretorio de dados."""
    candidates = [data_dir / CONFIG_FILENAME, data_dir.parent / CONFIG_FILENAME]
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            with candidate.open("r", encoding="utf-8", errors="replace") as handle:
                parsed = json.load(handle)
        except (OSError, json.JSONDecodeError):
            logger.warning("config_unreadable", path=str(candidate))
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _text(source: JsonObject, key: str) -> str | None:
    value = source.get(key)
    return value if isinstance(value, str) and value else None


class FileSystemAccountProbe:
    """Le identidade da conta a partir do sistema de arquivos."""

    def probe(self, data_dir: str) -> Account | None:
        path = Path(data_dir).expanduser()
        if not (path / PROJECTS_DIRNAME).is_dir():
            logger.info("projects_dir_missing", data_dir=str(path))
            return None

        config = _read_config(path) or {}
        oauth = config.get("oauthAccount")
        oauth_data: JsonObject = oauth if isinstance(oauth, dict) else {}

        email = _text(oauth_data, "emailAddress")
        display_name = _text(oauth_data, "displayName")
        label = display_name or email or path.name or str(path)

        return Account(
            id=account_id_for(path),
            label=label,
            data_dir=str(path),
            email=email,
            display_name=display_name,
            organization_uuid=_text(oauth_data, "organizationUuid"),
            seat_tier=_text(oauth_data, "seatTier"),
            billing_type=_text(oauth_data, "billingType"),
            account_uuid=_text(oauth_data, "accountUuid"),
            available=True,
        )
