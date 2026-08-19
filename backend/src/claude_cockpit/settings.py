"""Configuracao da aplicacao via variaveis de ambiente."""

from __future__ import annotations

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracao lida do ambiente (prefixo ``COCKPIT_``)."""

    model_config = SettingsConfigDict(
        env_prefix="COCKPIT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "127.0.0.1"
    port: int = 8787
    log_level: str = "INFO"

    #: Diretorios de dados do Claude Code detectados automaticamente.
    auto_detect_dirs: str = "~/.claude"
    #: Onde as contas registradas pelo usuario sao gravadas.
    accounts_file: str = "~/.claude-cockpit/accounts.json"
    #: Origens liberadas no CORS (frontend em dev roda em outra porta).
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    #: Exclusao apaga historico real de conversa. Desligada por padrao para que
    #: um dashboard exposto por engano nao consiga destruir dados.
    allow_delete: bool = False
    #: Sessoes excluidas e backups de transcript vao para ca antes de sumir.
    trash_dir: str = "~/.claude-cockpit/trash"

    @field_validator("log_level")
    @classmethod
    def _upper(cls, value: str) -> str:
        return value.upper()

    @property
    def auto_detect_paths(self) -> tuple[Path, ...]:
        return tuple(
            Path(item.strip()).expanduser()
            for item in self.auto_detect_dirs.split(",")
            if item.strip()
        )

    @property
    def accounts_path(self) -> Path:
        return Path(self.accounts_file).expanduser()

    @property
    def trash_path(self) -> Path:
        return Path(self.trash_dir).expanduser()

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


def load_settings() -> Settings:
    """Fail-fast: erro de configuracao aborta a inicializacao."""
    return Settings()


_MISSING = object()
_cached: object = _MISSING


def get_settings() -> Settings:
    global _cached
    if _cached is _MISSING:
        _cached = load_settings()
    assert isinstance(_cached, Settings)
    return _cached
