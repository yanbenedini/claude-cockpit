"""Endpoints de uso: visao geral, sessoes e detalhe de sessao."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from claude_cockpit.application.use_cases.plugins import ListPlugins
from claude_cockpit.application.use_cases.usage import (
    GetAccountOverview,
    GetSessionDetail,
    ListSessions,
)
from claude_cockpit.domain import pricing
from claude_cockpit.web.deps import (
    get_account_overview,
    get_list_plugins,
    get_list_sessions,
    get_session_detail,
)
from claude_cockpit.web.dtos import (
    ModelPriceOut,
    OverviewOut,
    PluginOut,
    PricingOut,
    SessionDetailOut,
    SessionSummaryOut,
)

router = APIRouter(prefix="/v1", tags=["usage"])


@router.get("/accounts/{account_id}/overview", response_model=OverviewOut)
async def account_overview(
    account_id: str,
    use_case: GetAccountOverview = Depends(get_account_overview),
) -> OverviewOut:
    return OverviewOut.of(use_case.execute(account_id))


@router.get("/accounts/{account_id}/plugins", response_model=list[PluginOut])
async def list_plugins(
    account_id: str,
    use_case: ListPlugins = Depends(get_list_plugins),
) -> list[PluginOut]:
    return [PluginOut.of(item) for item in use_case.execute(account_id)]


@router.get("/accounts/{account_id}/sessions", response_model=list[SessionSummaryOut])
async def list_sessions(
    account_id: str,
    search: str | None = Query(default=None, max_length=200),
    project: str | None = Query(default=None, max_length=500),
    limit: int | None = Query(default=None, ge=1, le=1000),
    use_case: ListSessions = Depends(get_list_sessions),
) -> list[SessionSummaryOut]:
    summaries = use_case.execute(account_id, search=search, project=project, limit=limit)
    return [SessionSummaryOut.of(item) for item in summaries]


@router.get(
    "/accounts/{account_id}/sessions/{session_id}",
    response_model=SessionDetailOut,
)
async def session_detail(
    account_id: str,
    session_id: str,
    use_case: GetSessionDetail = Depends(get_session_detail),
) -> SessionDetailOut:
    return SessionDetailOut.of(use_case.execute(account_id, session_id))


@router.get("/pricing", response_model=PricingOut)
async def current_pricing() -> PricingOut:
    """Tabela de precos usada nas estimativas."""
    today = datetime.now().date()
    return PricingOut(
        reference_date=today.isoformat(),
        cache_read_multiplier=pricing.CACHE_READ_MULTIPLIER,
        cache_write_5m_multiplier=pricing.CACHE_WRITE_5M_MULTIPLIER,
        cache_write_1h_multiplier=pricing.CACHE_WRITE_1H_MULTIPLIER,
        models=[
            ModelPriceOut(
                model=price.model_id,
                display_name=price.display_name,
                input_per_mtok=price.input_price(today),
                output_per_mtok=price.output_price(today),
                context_window=price.context_window,
            )
            for price in pricing.CATALOG.values()
        ],
    )
