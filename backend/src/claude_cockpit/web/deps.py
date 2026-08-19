"""Wiring das dependencias -- unico lugar que instancia adapters."""

from __future__ import annotations

from functools import lru_cache

from claude_cockpit.application.ports import (
    AccountProbe,
    AccountRepository,
    PluginReader,
    TranscriptWriter,
    UsageReader,
)
from claude_cockpit.application.use_cases.accounts import (
    ListAccounts,
    RegisterAccount,
    RemoveAccount,
    RenameAccount,
)
from claude_cockpit.application.use_cases.maintenance import (
    DeleteSession,
    DeleteTask,
    ListTrash,
    PurgeTrash,
    RestoreTrashItem,
)
from claude_cockpit.application.use_cases.plugins import ListPlugins
from claude_cockpit.application.use_cases.usage import (
    GetAccountOverview,
    GetSessionDetail,
    ListSessions,
)
from claude_cockpit.infrastructure.account_probe import FileSystemAccountProbe
from claude_cockpit.infrastructure.json_account_repository import JsonAccountRepository
from claude_cockpit.infrastructure.plugin_reader import FileSystemPluginReader
from claude_cockpit.infrastructure.transcript_writer import FileSystemTranscriptWriter
from claude_cockpit.infrastructure.usage_reader import CachedUsageReader
from claude_cockpit.settings import Settings, get_settings


@lru_cache(maxsize=1)
def _probe() -> AccountProbe:
    return FileSystemAccountProbe()


@lru_cache(maxsize=1)
def _usage_reader() -> UsageReader:
    return CachedUsageReader()


@lru_cache(maxsize=1)
def _plugin_reader() -> PluginReader:
    return FileSystemPluginReader()


@lru_cache(maxsize=1)
def get_writer() -> TranscriptWriter:
    settings: Settings = get_settings()
    return FileSystemTranscriptWriter(
        settings.trash_path,
        allow_delete=settings.allow_delete,
    )


@lru_cache(maxsize=1)
def _repository() -> AccountRepository:
    settings: Settings = get_settings()
    return JsonAccountRepository(
        settings.accounts_path,
        _probe(),
        auto_detect_dirs=settings.auto_detect_paths,
    )


def get_list_accounts() -> ListAccounts:
    return ListAccounts(_repository())


def get_register_account() -> RegisterAccount:
    return RegisterAccount(_repository(), _probe())


def get_remove_account() -> RemoveAccount:
    return RemoveAccount(_repository())


def get_rename_account() -> RenameAccount:
    return RenameAccount(_repository())


def get_account_overview() -> GetAccountOverview:
    return GetAccountOverview(_repository(), _usage_reader())


def get_list_sessions() -> ListSessions:
    return ListSessions(_repository(), _usage_reader())


def get_session_detail() -> GetSessionDetail:
    return GetSessionDetail(_repository(), _usage_reader())


def get_list_plugins() -> ListPlugins:
    return ListPlugins(_repository(), _plugin_reader())


def get_delete_session() -> DeleteSession:
    return DeleteSession(_repository(), get_writer(), _usage_reader())


def get_delete_task() -> DeleteTask:
    return DeleteTask(_repository(), get_writer(), _usage_reader())


def get_list_trash() -> ListTrash:
    return ListTrash(get_writer())


def get_restore_trash_item() -> RestoreTrashItem:
    return RestoreTrashItem(get_writer(), _usage_reader())


def get_purge_trash() -> PurgeTrash:
    return PurgeTrash(get_writer())


def reset_dependencies() -> None:
    """Limpa os caches -- usado nos testes."""
    _probe.cache_clear()
    _usage_reader.cache_clear()
    _plugin_reader.cache_clear()
    _repository.cache_clear()
    get_writer.cache_clear()
