"""Leitura das sessoes de uma conta, com cache por mtime.

Transcripts podem chegar a alguns megabytes. O cache guarda a sessao ja
processada e so reprocessa quando o arquivo muda (mtime + tamanho).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

import structlog

from claude_cockpit.domain.entities import Account, Session
from claude_cockpit.infrastructure.account_probe import PROJECTS_DIRNAME
from claude_cockpit.infrastructure.transcript_reader import TranscriptParser

logger = structlog.get_logger(__name__)


class CachedUsageReader:
    """Le e mantem em memoria as sessoes de cada conta."""

    def __init__(self, parser: TranscriptParser | None = None) -> None:
        self._parser = parser or TranscriptParser()
        self._cache: dict[str, tuple[float, int, Session]] = {}
        self._lock = RLock()

    def load_sessions(self, account: Account) -> list[Session]:
        projects_root = Path(account.data_dir).expanduser() / PROJECTS_DIRNAME
        if not projects_root.is_dir():
            return []

        sessions: list[Session] = []
        for transcript in sorted(projects_root.glob("*/*.jsonl")):
            session = self._load_one(transcript, transcript.parent.name)
            if session is not None:
                sessions.append(session)
        sessions.sort(key=lambda item: (item.ended_at is None, item.ended_at), reverse=True)
        return sessions

    def load_session(self, account: Account, session_id: str) -> Session | None:
        projects_root = Path(account.data_dir).expanduser() / PROJECTS_DIRNAME
        if not projects_root.is_dir():
            return None
        for transcript in projects_root.glob(f"*/{session_id}.jsonl"):
            return self._load_one(transcript, transcript.parent.name)
        return None

    def invalidate(self) -> None:
        """Descarta o cache -- usado depois de alterar transcripts em disco."""
        with self._lock:
            self._cache.clear()

    def _load_one(self, transcript: Path, project_slug: str) -> Session | None:
        try:
            stat = transcript.stat()
        except OSError:
            return None

        key = str(transcript)
        signature = (stat.st_mtime, stat.st_size)
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None and (cached[0], cached[1]) == signature:
                return cached[2]

        try:
            session = self._parser.parse(transcript, project_slug)
        except OSError:
            logger.warning("transcript_unreadable", path=key)
            return None
        if session is None:
            return None
        session.size_bytes = stat.st_size
        if session.ended_at is None:
            # Sessao sem timestamp proprio: usa a data do arquivo para ordenar.
            session.ended_at = datetime.fromtimestamp(stat.st_mtime, tz=UTC)
            session.started_at = session.started_at or session.ended_at

        with self._lock:
            self._cache[key] = (signature[0], signature[1], session)
        return session
