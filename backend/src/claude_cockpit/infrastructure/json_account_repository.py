"""Repositorio de contas registradas, persistido em JSON.

O arquivo guarda apenas rotulo e caminho -- nenhum segredo, nenhum token.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from threading import RLock

import structlog

from claude_cockpit.application.ports import AccountProbe
from claude_cockpit.domain.entities import Account
from claude_cockpit.types import JsonObject

logger = structlog.get_logger(__name__)


class JsonAccountRepository:
    """Persiste as contas registradas em um arquivo JSON."""

    def __init__(
        self,
        storage_path: Path,
        probe: AccountProbe,
        *,
        auto_detect_dirs: tuple[Path, ...] = (),
    ) -> None:
        self._path = storage_path
        self._probe = probe
        self._auto_detect_dirs = auto_detect_dirs
        self._lock = RLock()

    def list_all(self) -> list[Account]:
        with self._lock:
            registered = self._load_registered()
            accounts: dict[str, Account] = {}

            for data_dir in self._auto_detect_dirs:
                detected = self._probe.probe(str(data_dir))
                if detected is not None:
                    accounts[detected.id] = replace(detected, is_auto_detected=True)

            for entry in registered:
                data_dir = Path(str(entry.get("data_dir", "")))
                if not str(data_dir):
                    continue
                probed = self._probe.probe(str(data_dir))
                label = entry.get("label")
                if probed is None:
                    account_id = str(entry.get("id") or "")
                    accounts[account_id] = Account(
                        id=account_id,
                        label=str(label or data_dir.name),
                        data_dir=str(data_dir),
                        available=False,
                    )
                    continue
                accounts[probed.id] = replace(
                    probed,
                    label=label if isinstance(label, str) and label else probed.label,
                    is_auto_detected=accounts.get(probed.id, probed).is_auto_detected,
                )

            return sorted(
                accounts.values(),
                key=lambda account: (not account.is_auto_detected, account.label.lower()),
            )

    def get(self, account_id: str) -> Account | None:
        for account in self.list_all():
            if account.id == account_id:
                return account
        return None

    def add(self, account: Account) -> Account:
        with self._lock:
            registered = self._load_registered()
            filtered = [
                entry for entry in registered if str(entry.get("data_dir")) != account.data_dir
            ]
            filtered.append(
                {"id": account.id, "label": account.label, "data_dir": account.data_dir}
            )
            self._save_registered(filtered)
        logger.info("account_registered", account_id=account.id)
        return account

    def remove(self, account_id: str) -> bool:
        with self._lock:
            registered = self._load_registered()
            remaining = [entry for entry in registered if str(entry.get("id")) != account_id]
            if len(remaining) == len(registered):
                return False
            self._save_registered(remaining)
        logger.info("account_removed", account_id=account_id)
        return True

    def rename(self, account_id: str, label: str) -> Account | None:
        with self._lock:
            registered = self._load_registered()
            target = self.get(account_id)
            if target is None:
                return None
            entries = [entry for entry in registered if str(entry.get("id")) != account_id]
            entries.append({"id": account_id, "label": label, "data_dir": target.data_dir})
            self._save_registered(entries)
        return self.get(account_id)

    def _load_registered(self) -> list[JsonObject]:
        if not self._path.is_file():
            return []
        try:
            with self._path.open("r", encoding="utf-8") as handle:
                parsed = json.load(handle)
        except (OSError, json.JSONDecodeError):
            logger.warning("account_store_unreadable", path=str(self._path))
            return []
        if not isinstance(parsed, list):
            return []
        return [entry for entry in parsed if isinstance(entry, dict)]

    def _save_registered(self, entries: list[JsonObject]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump(entries, handle, indent=2, ensure_ascii=False)
        temporary.replace(self._path)
