"""Stripe checkout + portal session endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import get_settings
from ..db import get_db
from ..models import User
from ..services import billing

router = APIRouter(prefix="/v1/billing", tags=["billing"])


class CheckoutResponse(BaseModel):
    url: str


class CheckoutRequest(BaseModel):
    plan: str  # "pro" | "teams"


@router.post("/checkout", response_model=CheckoutResponse)
async def create_checkout(
    body: CheckoutRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CheckoutResponse:
    settings = get_settings()
    price = {
        "pro": settings.stripe_price_pro_monthly,
        "teams": settings.stripe_price_teams_monthly,
    }.get(body.plan)
    if not price:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid plan")

    if not user.stripe_customer_id:
        customer_id = billing.create_customer(user.email, user.clerk_user_id)
        user.stripe_customer_id = customer_id
        await db.flush()
    url = billing.create_checkout_session(
        customer_id=user.stripe_customer_id,
        price_id=price,
        success_url=f"{settings.app_base_url}/dashboard?upgrade=success",
        cancel_url=f"{settings.app_base_url}/dashboard?upgrade=cancel",
    )
    return CheckoutResponse(url=url)


@router.post("/portal", response_model=CheckoutResponse)
async def create_portal(
    user: User = Depends(get_current_user),
) -> CheckoutResponse:
    settings = get_settings()
    if not user.stripe_customer_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No Stripe customer on file")
    url = billing.create_portal_session(
        user.stripe_customer_id, return_url=f"{settings.app_base_url}/dashboard"
    )
    return CheckoutResponse(url=url)
