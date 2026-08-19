"""Endpoints de contas."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from claude_cockpit.application.use_cases.accounts import (
    ListAccounts,
    RegisterAccount,
    RemoveAccount,
    RenameAccount,
)
from claude_cockpit.web.deps import (
    get_list_accounts,
    get_register_account,
    get_remove_account,
    get_rename_account,
)
from claude_cockpit.web.dtos import AccountOut, RegisterAccountIn, RenameAccountIn

router = APIRouter(prefix="/v1/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountOut])
async def list_accounts(
    use_case: ListAccounts = Depends(get_list_accounts),
) -> list[AccountOut]:
    return [AccountOut.of(account) for account in use_case.execute()]


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
async def register_account(
    payload: RegisterAccountIn,
    use_case: RegisterAccount = Depends(get_register_account),
) -> AccountOut:
    account = use_case.execute(payload.data_dir, payload.label)
    return AccountOut.of(account)


@router.patch("/{account_id}", response_model=AccountOut)
async def rename_account(
    account_id: str,
    payload: RenameAccountIn,
    use_case: RenameAccount = Depends(get_rename_account),
) -> AccountOut:
    return AccountOut.of(use_case.execute(account_id, payload.label))


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_account(
    account_id: str,
    use_case: RemoveAccount = Depends(get_remove_account),
) -> None:
    use_case.execute(account_id)
