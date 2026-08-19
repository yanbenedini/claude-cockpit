"""Casos de uso de gerenciamento de contas."""

from __future__ import annotations

from claude_cockpit.application.ports import AccountProbe, AccountRepository
from claude_cockpit.domain.entities import Account


class AccountNotFoundError(Exception):
    """Conta nao registrada."""


class InvalidAccountDirectoryError(Exception):
    """Diretorio nao contem dados do Claude Code."""


class ListAccounts:
    def __init__(self, accounts: AccountRepository) -> None:
        self._accounts = accounts

    def execute(self) -> list[Account]:
        return self._accounts.list_all()


class RegisterAccount:
    """Registra um diretorio de dados como conta do dashboard."""

    def __init__(self, accounts: AccountRepository, probe: AccountProbe) -> None:
        self._accounts = accounts
        self._probe = probe

    def execute(self, data_dir: str, label: str | None = None) -> Account:
        probed = self._probe.probe(data_dir)
        if probed is None:
            raise InvalidAccountDirectoryError(data_dir)
        if label:
            probed = Account(
                id=probed.id,
                label=label,
                data_dir=probed.data_dir,
                email=probed.email,
                display_name=probed.display_name,
                organization_uuid=probed.organization_uuid,
                seat_tier=probed.seat_tier,
                billing_type=probed.billing_type,
                account_uuid=probed.account_uuid,
            )
        return self._accounts.add(probed)


class RemoveAccount:
    def __init__(self, accounts: AccountRepository) -> None:
        self._accounts = accounts

    def execute(self, account_id: str) -> None:
        if not self._accounts.remove(account_id):
            raise AccountNotFoundError(account_id)


class RenameAccount:
    def __init__(self, accounts: AccountRepository) -> None:
        self._accounts = accounts

    def execute(self, account_id: str, label: str) -> Account:
        renamed = self._accounts.rename(account_id, label)
        if renamed is None:
            raise AccountNotFoundError(account_id)
        return renamed
