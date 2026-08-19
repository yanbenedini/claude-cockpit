"""Caso de uso de leitura dos plugins instalados de uma conta."""

from __future__ import annotations

from claude_cockpit.application.ports import AccountRepository, PluginReader
from claude_cockpit.application.use_cases.accounts import AccountNotFoundError
from claude_cockpit.domain.entities import Plugin


class ListPlugins:
    """Lista os plugins do Claude Code instalados no diretorio de dados de uma conta."""

    def __init__(self, accounts: AccountRepository, plugins: PluginReader) -> None:
        self._accounts = accounts
        self._plugins = plugins

    def execute(self, account_id: str) -> list[Plugin]:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        return self._plugins.list_plugins(account)
