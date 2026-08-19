"""Casos de uso de leitura de uso (visao geral, sessoes, detalhe)."""

from __future__ import annotations

from claude_cockpit.application.ports import AccountRepository, UsageReader
from claude_cockpit.application.use_cases.accounts import AccountNotFoundError
from claude_cockpit.domain.entities import Session
from claude_cockpit.domain.metrics import (
    AccountOverview,
    SessionSummary,
    build_overview,
    summarize_session,
)


class SessionNotFoundError(Exception):
    """Sessao inexistente na conta."""


class _AccountScoped:
    def __init__(self, accounts: AccountRepository, usage: UsageReader) -> None:
        self._accounts = accounts
        self._usage = usage

    def _sessions_for(self, account_id: str) -> list[Session]:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        return self._usage.load_sessions(account)


class GetAccountOverview(_AccountScoped):
    """Consolida todo o uso de uma conta."""

    def execute(self, account_id: str) -> AccountOverview:
        return build_overview(account_id, self._sessions_for(account_id))


class ListSessions(_AccountScoped):
    """Lista as sessoes de uma conta, mais recentes primeiro."""

    def execute(
        self,
        account_id: str,
        *,
        search: str | None = None,
        project: str | None = None,
        limit: int | None = None,
    ) -> list[SessionSummary]:
        sessions = self._sessions_for(account_id)
        if project:
            sessions = [item for item in sessions if item.project_path == project]
        if search:
            needle = search.casefold()
            sessions = [item for item in sessions if _matches(item, needle)]
        summaries = [summarize_session(item) for item in sessions]
        if limit is not None:
            summaries = summaries[:limit]
        return summaries


class GetSessionDetail:
    """Devolve uma sessao completa, com tasks e timeline de contexto."""

    def __init__(self, accounts: AccountRepository, usage: UsageReader) -> None:
        self._accounts = accounts
        self._usage = usage

    def execute(self, account_id: str, session_id: str) -> Session:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        session = self._usage.load_session(account, session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session


def _matches(session: Session, needle: str) -> bool:
    haystack = [session.session_id, session.project_path, session.title or ""]
    haystack.extend(task.prompt_preview for task in session.tasks)
    return any(needle in value.casefold() for value in haystack)
