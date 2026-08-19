"""Testes do leitor de plugins do Claude Code."""

from __future__ import annotations

import json
from pathlib import Path

from claude_cockpit.domain.entities import Account
from claude_cockpit.infrastructure.plugin_reader import FileSystemPluginReader


def _account(data_dir: Path) -> Account:
    return Account(id="acc", label="Teste", data_dir=str(data_dir))


def _write_installed_plugins(data_dir: Path, plugins: dict[str, object]) -> None:
    plugins_dir = data_dir / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    (plugins_dir / "installed_plugins.json").write_text(
        json.dumps({"version": 2, "plugins": plugins}), encoding="utf-8"
    )


def test_missing_installed_plugins_file_yields_no_plugins(data_dir: Path) -> None:
    assert FileSystemPluginReader().list_plugins(_account(data_dir)) == []


def test_reads_plugin_install_metadata(data_dir: Path) -> None:
    _write_installed_plugins(
        data_dir,
        {
            "superpowers@claude-plugins-official": [
                {
                    "scope": "user",
                    "installPath": str(data_dir / "plugins/cache/superpowers"),
                    "version": "6.3.0",
                    "installedAt": "2026-08-14T11:33:12.204Z",
                    "lastUpdated": "2026-08-19T11:58:56.813Z",
                }
            ]
        },
    )
    (data_dir / "settings.json").write_text(
        json.dumps({"enabledPlugins": {"superpowers@claude-plugins-official": True}}),
        encoding="utf-8",
    )
    (data_dir / "plugins/known_marketplaces.json").write_text(
        json.dumps(
            {
                "claude-plugins-official": {
                    "source": {"source": "github", "repo": "anthropics/claude-plugins-official"}
                }
            }
        ),
        encoding="utf-8",
    )
    manifest_dir = data_dir / "plugins/cache/superpowers/.claude-plugin"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "plugin.json").write_text(
        json.dumps(
            {
                "description": "Core skills library",
                "author": {"name": "Jesse Vincent"},
                "homepage": "https://github.com/obra/superpowers",
            }
        ),
        encoding="utf-8",
    )

    plugins = FileSystemPluginReader().list_plugins(_account(data_dir))

    assert len(plugins) == 1
    plugin = plugins[0]
    assert plugin.key == "superpowers@claude-plugins-official"
    assert plugin.name == "superpowers"
    assert plugin.marketplace == "claude-plugins-official"
    assert plugin.version == "6.3.0"
    assert plugin.scope == "user"
    assert plugin.enabled is True
    assert plugin.description == "Core skills library"
    assert plugin.author == "Jesse Vincent"
    assert plugin.homepage == "https://github.com/obra/superpowers"
    assert plugin.marketplace_repo == "anthropics/claude-plugins-official"
    assert plugin.installed_at is not None
    assert plugin.last_updated is not None


def test_plugin_not_listed_in_enabled_plugins_is_disabled(data_dir: Path) -> None:
    _write_installed_plugins(
        data_dir,
        {"caveman@caveman": [{"scope": "user", "installPath": "/nao/existe", "version": "1.0.0"}]},
    )

    plugins = FileSystemPluginReader().list_plugins(_account(data_dir))

    assert len(plugins) == 1
    assert plugins[0].enabled is False
    assert plugins[0].description is None


def test_missing_manifest_does_not_break_reading(data_dir: Path) -> None:
    _write_installed_plugins(
        data_dir,
        {
            "foo@bar": [
                {"scope": "project", "installPath": str(data_dir / "nope"), "version": "0.1.0"}
            ]
        },
    )

    plugins = FileSystemPluginReader().list_plugins(_account(data_dir))

    assert len(plugins) == 1
    assert plugins[0].scope == "project"
    assert plugins[0].description is None
