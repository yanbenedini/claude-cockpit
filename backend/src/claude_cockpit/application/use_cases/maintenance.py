"""Casos de uso de manutencao: excluir sessao ou task e administrar a lixeira."""

from __future__ import annotations

from claude_cockpit.application.ports import AccountRepository, TranscriptWriter, UsageReader
from claude_cockpit.application.use_cases.accounts import AccountNotFoundError
from claude_cockpit.application.use_cases.usage import SessionNotFoundError
from claude_cockpit.domain.entities import Account, TrashedItem
from claude_cockpit.infrastructure.transcript_writer import DeleteOutcome


class _WriterScoped:
    def __init__(
        self,
        accounts: AccountRepository,
        writer: TranscriptWriter,
        usage: UsageReader,
    ) -> None:
        self._accounts = accounts
        self._writer = writer
        self._usage = usage

    def _account(self, account_id: str) -> Account:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        return account


class DeleteSession(_WriterScoped):
    """Exclui uma sessao inteira (por padrao movendo para a lixeira)."""

    def execute(self, account_id: str, session_id: str, *, hard: bool = False) -> DeleteOutcome:
        account = self._account(account_id)
        if self._usage.load_session(account, session_id) is None:
            raise SessionNotFoundError(session_id)
        outcome = self._writer.delete_session(account, session_id, hard=hard)
        self._usage.invalidate()
        return outcome


class DeleteTask(_WriterScoped):
    """Remove uma task de dentro da sessao, guardando backup antes."""

    def execute(self, account_id: str, session_id: str, task_index: int) -> DeleteOutcome:
        account = self._account(account_id)
        session = self._usage.load_session(account, session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        outcome = self._writer.delete_task(account, session_id, task_index)
        self._usage.invalidate()
        return outcome


class ListTrash:
    def __init__(self, writer: TranscriptWriter) -> None:
        self._writer = writer

    def execute(self) -> tuple[list[TrashedItem], int]:
        items = self._writer.list_trash()
        return items, sum(item.size_bytes for item in items)


class RestoreTrashItem:
    def __init__(self, writer: TranscriptWriter, usage: UsageReader) -> None:
        self._writer = writer
        self._usage = usage

    def execute(self, trash_id: str) -> TrashedItem:
        item = self._writer.restore(trash_id)
        self._usage.invalidate()
        return item


class PurgeTrash:
    def __init__(self, writer: TranscriptWriter) -> None:
        self._writer = writer

    def execute(self, trash_id: str | None = None) -> int:
        return self._writer.purge(trash_id)
