"""Erros HTTP em formato Problem Details (RFC 7807)."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from claude_cockpit.application.use_cases.accounts import (
    AccountNotFoundError,
    InvalidAccountDirectoryError,
)
from claude_cockpit.application.use_cases.usage import SessionNotFoundError
from claude_cockpit.infrastructure.transcript_writer import (
    DeleteNotAllowedError,
    TaskNotFoundError,
    TranscriptNotFoundError,
    TrashItemNotFoundError,
    TrashWriteError,
)

PROBLEM_MEDIA_TYPE = "application/problem+json"


def problem(
    *,
    status: int,
    title: str,
    detail: str,
    problem_type: str = "about:blank",
    instance: str | None = None,
) -> JSONResponse:
    body: dict[str, object] = {
        "type": problem_type,
        "title": title,
        "status": status,
        "detail": detail,
    }
    if instance:
        body["instance"] = instance
    return JSONResponse(status_code=status, content=body, media_type=PROBLEM_MEDIA_TYPE)


def register_error_handlers(app: FastAPI) -> None:
    """Mapeia excecoes de dominio para Problem Details."""

    @app.exception_handler(AccountNotFoundError)
    async def _account_not_found(request: Request, exc: AccountNotFoundError) -> JSONResponse:
        return problem(
            status=404,
            title="Account not found",
            detail=f"No account registered with id {exc.args[0]!r}",
            problem_type="https://claude-cockpit/errors/account-not-found",
            instance=str(request.url.path),
        )

    @app.exception_handler(SessionNotFoundError)
    async def _session_not_found(request: Request, exc: SessionNotFoundError) -> JSONResponse:
        return problem(
            status=404,
            title="Session not found",
            detail=f"No session with id {exc.args[0]!r} in this account",
            problem_type="https://claude-cockpit/errors/session-not-found",
            instance=str(request.url.path),
        )

    @app.exception_handler(DeleteNotAllowedError)
    async def _delete_disabled(request: Request, exc: DeleteNotAllowedError) -> JSONResponse:
        del exc
        return problem(
            status=403,
            title="Delete disabled",
            detail=(
                "Deleting transcripts is disabled. Set COCKPIT_ALLOW_DELETE=true and mount the "
                "Claude data directory as writable to enable it."
            ),
            problem_type="https://claude-cockpit/errors/delete-disabled",
            instance=str(request.url.path),
        )

    @app.exception_handler(TranscriptNotFoundError)
    async def _transcript_missing(request: Request, exc: TranscriptNotFoundError) -> JSONResponse:
        return problem(
            status=404,
            title="Transcript not found",
            detail=f"No transcript file for session {exc.args[0]!r}",
            problem_type="https://claude-cockpit/errors/transcript-not-found",
            instance=str(request.url.path),
        )

    @app.exception_handler(TaskNotFoundError)
    async def _task_missing(request: Request, exc: TaskNotFoundError) -> JSONResponse:
        return problem(
            status=404,
            title="Task not found",
            detail=f"Session has no task with index {exc.args[0]!r}",
            problem_type="https://claude-cockpit/errors/task-not-found",
            instance=str(request.url.path),
        )

    @app.exception_handler(TrashItemNotFoundError)
    async def _trash_missing(request: Request, exc: TrashItemNotFoundError) -> JSONResponse:
        return problem(
            status=404,
            title="Trash item not found",
            detail=f"No trashed transcript with id {exc.args[0]!r}",
            problem_type="https://claude-cockpit/errors/trash-item-not-found",
            instance=str(request.url.path),
        )

    @app.exception_handler(TrashWriteError)
    async def _trash_write_failed(request: Request, exc: TrashWriteError) -> JSONResponse:
        return problem(
            status=409,
            title="Filesystem write failed",
            detail=(
                f"Could not write to disk: {exc.args[0]}. "
                "The Claude data directory may be mounted read-only."
            ),
            problem_type="https://claude-cockpit/errors/filesystem-write-failed",
            instance=str(request.url.path),
        )

    @app.exception_handler(InvalidAccountDirectoryError)
    async def _invalid_dir(request: Request, exc: InvalidAccountDirectoryError) -> JSONResponse:
        return problem(
            status=422,
            title="Invalid Claude data directory",
            detail=(
                f"{exc.args[0]!r} has no 'projects' directory. "
                "Point to a Claude Code data directory such as ~/.claude"
            ),
            problem_type="https://claude-cockpit/errors/invalid-data-directory",
            instance=str(request.url.path),
        )
