"""Stripe + Clerk webhooks."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from svix.webhooks import Webhook, WebhookVerificationError

from ..config import get_settings
from ..db import get_db
from ..logging_setup import get_logger
from ..models import User
from ..services import billing

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])
log = get_logger(__name__)


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if stripe_signature is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Missing signature")
    payload = await request.body()
    try:
        event = billing.verify_webhook_signature(payload, stripe_signature)
    except Exception as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid signature: {exc}") from exc

    etype = event.get("type", "")
    data_obj = event.get("data", {}).get("object", {})

    if etype in ("checkout.session.completed", "customer.subscription.updated"):
        customer_id = data_obj.get("customer")
        items = data_obj.get("items", {}).get("data", [])
        price_id = items[0]["price"]["id"] if items else None
        if price_id and customer_id:
            plan = billing.plan_from_price(price_id)
            await db.execute(
                update(User).where(User.stripe_customer_id == customer_id).values(plan=plan)
            )
    elif etype in ("customer.subscription.deleted",):
        customer_id = data_obj.get("customer")
        if customer_id:
            await db.execute(
                update(User).where(User.stripe_customer_id == customer_id).values(plan="free")
            )

    return {"received": True}


@router.post("/clerk")
async def clerk_webhook(
    request: Request,
    svix_id: str | None = Header(default=None, alias="svix-id"),
    svix_timestamp: str | None = Header(default=None, alias="svix-timestamp"),
    svix_signature: str | None = Header(default=None, alias="svix-signature"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    settings = get_settings()
    if not (svix_id and svix_timestamp and svix_signature):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Missing svix headers")
    body = await request.body()
    try:
        wh = Webhook(settings.clerk_webhook_signing_secret)
        evt = wh.verify(
            body,
            {
                "svix-id": svix_id,
                "svix-timestamp": svix_timestamp,
                "svix-signature": svix_signature,
            },
        )
    except WebhookVerificationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid signature: {exc}") from exc

    etype = evt.get("type", "")
    data = evt.get("data", {})
    if etype == "user.created":
        clerk_id = data.get("id")
        emails = data.get("email_addresses", [])
        primary_id = data.get("primary_email_address_id")
        email = next((e["email_address"] for e in emails if e.get("id") == primary_id), None)
        if clerk_id and email:
            stmt = select(User).where(User.clerk_user_id == clerk_id)
            if (await db.execute(stmt)).scalar_one_or_none() is None:
                db.add(User(clerk_user_id=clerk_id, email=email))
    elif etype == "user.deleted":
        clerk_id = data.get("id")
        if clerk_id:
            await db.execute(
                update(User).where(User.clerk_user_id == clerk_id).values(email="deleted@linguadoc.app")
            )
    return {"received": True}
