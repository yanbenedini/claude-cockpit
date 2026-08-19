"""Leitura dos plugins do Claude Code instalados no diretorio de dados de uma conta.

Correlaciona tres arquivos que o Claude Code mantem, nenhum deles pensado para
consumo externo:

* ``plugins/installed_plugins.json`` -- o que esta instalado (versao, path, datas).
* ``settings.json`` -- ``enabledPlugins``, se cada instalacao esta ligada.
* ``plugins/known_marketplaces.json`` -- de onde cada marketplace veio.

Descricao, autor e homepage vem do manifesto do proprio plugin
(``<installPath>/.claude-plugin/plugin.json``), quando presente.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import structlog

from claude_cockpit.domain.entities import Account, Plugin
from claude_cockpit.types import JsonObject

logger = structlog.get_logger(__name__)

INSTALLED_PLUGINS_FILENAME = "plugins/installed_plugins.json"
MARKETPLACES_FILENAME = "plugins/known_marketplaces.json"
SETTINGS_FILENAME = "settings.json"
MANIFEST_RELATIVE_PATH = ".claude-plugin/plugin.json"


def _read_json(path: Path) -> JsonObject | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            parsed = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _parse_timestamp(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _text(source: JsonObject, key: str) -> str | None:
    value = source.get(key)
    return value if isinstance(value, str) and value else None


def _marketplace_repo(marketplaces: JsonObject, marketplace: str) -> str | None:
    entry = marketplaces.get(marketplace)
    if not isinstance(entry, dict):
        return None
    source = entry.get("source")
    if not isinstance(source, dict):
        return None
    return _text(source, "repo")


def _manifest(install_path: str) -> JsonObject:
    manifest_path = Path(install_path).expanduser() / MANIFEST_RELATIVE_PATH
    return _read_json(manifest_path) or {}


def _manifest_author(manifest: JsonObject) -> str | None:
    author = manifest.get("author")
    if isinstance(author, str) and author:
        return author
    if isinstance(author, dict):
        return _text(author, "name")
    return None


class FileSystemPluginReader:
    """Le os plugins instalados a partir do diretorio de dados de uma conta."""

    def list_plugins(self, account: Account) -> list[Plugin]:
        root = Path(account.data_dir).expanduser()
        installed = _read_json(root / INSTALLED_PLUGINS_FILENAME)
        if installed is None:
            return []

        entries = installed.get("plugins")
        if not isinstance(entries, dict):
            return []

        enabled_map = _read_json(root / SETTINGS_FILENAME) or {}
        enabled_plugins = enabled_map.get("enabledPlugins")
        if not isinstance(enabled_plugins, dict):
            enabled_plugins = {}

        marketplaces = _read_json(root / MARKETPLACES_FILENAME) or {}

        plugins: list[Plugin] = []
        for key, installs in entries.items():
            if not isinstance(installs, list):
                continue
            name, _, marketplace = key.rpartition("@")
            name = name or key
            for install in installs:
                if not isinstance(install, dict):
                    continue
                install_path = install.get("installPath")
                manifest = _manifest(install_path) if isinstance(install_path, str) else {}
                plugins.append(
                    Plugin(
                        key=key,
                        name=name,
                        marketplace=marketplace,
                        version=_text(install, "version") or "unknown",
                        scope=_text(install, "scope") or "user",
                        enabled=bool(enabled_plugins.get(key, False)),
                        description=_text(manifest, "description"),
                        author=_manifest_author(manifest),
                        homepage=_text(manifest, "homepage"),
                        marketplace_repo=_marketplace_repo(marketplaces, marketplace),
                        installed_at=_parse_timestamp(install.get("installedAt")),
                        last_updated=_parse_timestamp(install.get("lastUpdated")),
                    )
                )

        plugins.sort(key=lambda plugin: (plugin.marketplace, plugin.name))
        return plugins
