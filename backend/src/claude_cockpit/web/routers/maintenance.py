"""Endpoints de manutencao: exclusao de sessao/task e lixeira.

Toda rota aqui altera dados em disco. Elas so respondem quando
``COCKPIT_ALLOW_DELETE`` esta ligado.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from claude_cockpit.application.use_cases.maintenance import (
    DeleteSession,
    DeleteTask,
    ListTrash,
    PurgeTrash,
    RestoreTrashItem,
)
from claude_cockpit.web.deps import (
    get_delete_session,
    get_delete_task,
    get_list_trash,
    get_purge_trash,
    get_restore_trash_item,
    get_writer,
)
from claude_cockpit.web.dtos import (
    DeleteOutcomeOut,
    PurgeOut,
    TrashedItemOut,
    TrashOut,
)

router = APIRouter(prefix="/v1", tags=["maintenance"])


@router.delete(
    "/accounts/{account_id}/sessions/{session_id}",
    response_model=DeleteOutcomeOut,
)
async def delete_session(
    account_id: str,
    session_id: str,
    hard: bool = Query(
        default=False,
        description="Apaga definitivamente em vez de mover para a lixeira",
    ),
    use_case: DeleteSession = Depends(get_delete_session),
) -> DeleteOutcomeOut:
    return DeleteOutcomeOut.of(use_case.execute(account_id, session_id, hard=hard))


@router.delete(
    "/accounts/{account_id}/sessions/{session_id}/tasks/{task_index}",
    response_model=DeleteOutcomeOut,
)
async def delete_task(
    account_id: str,
    session_id: str,
    task_index: int,
    use_case: DeleteTask = Depends(get_delete_task),
) -> DeleteOutcomeOut:
    """Remove uma task. Um backup do transcript vai para a lixeira antes."""
    return DeleteOutcomeOut.of(use_case.execute(account_id, session_id, task_index))


@router.get("/trash", response_model=TrashOut)
async def list_trash(
    use_case: ListTrash = Depends(get_list_trash),
) -> TrashOut:
    items, total = use_case.execute()
    return TrashOut(
        delete_enabled=get_writer().allow_delete,
        total_bytes=total,
        items=[TrashedItemOut.of(item) for item in items],
    )


@router.post("/trash/{trash_id}/restore", response_model=TrashedItemOut)
async def restore_trash_item(
    trash_id: str,
    use_case: RestoreTrashItem = Depends(get_restore_trash_item),
) -> TrashedItemOut:
    return TrashedItemOut.of(use_case.execute(trash_id))


@router.delete("/trash/{trash_id}", response_model=PurgeOut)
async def purge_trash_item(
    trash_id: str,
    use_case: PurgeTrash = Depends(get_purge_trash),
) -> PurgeOut:
    return PurgeOut(bytes_freed=use_case.execute(trash_id))


@router.delete("/trash", response_model=PurgeOut)
async def purge_trash(
    use_case: PurgeTrash = Depends(get_purge_trash),
) -> PurgeOut:
    """Esvazia a lixeira."""
    return PurgeOut(bytes_freed=use_case.execute(None))
