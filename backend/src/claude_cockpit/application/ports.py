"""Ports (contratos) usados pelos casos de uso."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from claude_cockpit.domain.entities import Account, Plugin, Session, TrashedItem

if TYPE_CHECKING:
    from claude_cockpit.infrastructure.transcript_writer import DeleteOutcome


class AccountRepository(Protocol):
    """Persistencia das contas registradas no dashboard."""

    def list_all(self) -> list[Account]: ...

    def get(self, account_id: str) -> Account | None: ...

    def add(self, account: Account) -> Account: ...

    def remove(self, account_id: str) -> bool: ...

    def rename(self, account_id: str, label: str) -> Account | None: ...


class AccountProbe(Protocol):
    """Le a identidade de uma conta a partir de um diretorio de dados."""

    def probe(self, data_dir: str) -> Account | None: ...


class UsageReader(Protocol):
    """Le as sessoes de uso de uma conta."""

    def load_sessions(self, account: Account) -> list[Session]: ...

    def load_session(self, account: Account, session_id: str) -> Session | None: ...

    def invalidate(self) -> None: ...


class PluginReader(Protocol):
    """Le os plugins do Claude Code instalados no diretorio de dados de uma conta."""

    def list_plugins(self, account: Account) -> list[Plugin]: ...


class TranscriptWriter(Protocol):
    """Exclusao de sessoes e tasks, com lixeira."""

    @property
    def allow_delete(self) -> bool: ...

    def delete_session(
        self, account: Account, session_id: str, *, hard: bool = False
    ) -> DeleteOutcome: ...

    def delete_task(self, account: Account, session_id: str, task_index: int) -> DeleteOutcome: ...

    def list_trash(self) -> list[TrashedItem]: ...

    def trash_size_bytes(self) -> int: ...

    def restore(self, trash_id: str) -> TrashedItem: ...

    def purge(self, trash_id: str | None = None) -> int: ...
