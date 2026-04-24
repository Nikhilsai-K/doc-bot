"""Stripe billing helpers: customer creation, checkout sessions, webhook handling."""

from __future__ import annotations

from typing import Any

import stripe

from ..config import get_settings

_initialized = False


def _init() -> None:
    global _initialized
    if _initialized:
        return
    stripe.api_key = get_settings().stripe_secret_key
    _initialized = True


def create_customer(email: str, clerk_user_id: str) -> str:
    _init()
    customer = stripe.Customer.create(email=email, metadata={"clerk_user_id": clerk_user_id})
    return customer.id


def create_checkout_session(
    *,
    customer_id: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
) -> str:
    _init()
    session = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
        allow_promotion_codes=True,
    )
    return session.url or ""


def create_portal_session(customer_id: str, return_url: str) -> str:
    _init()
    session = stripe.billing_portal.Session.create(customer=customer_id, return_url=return_url)
    return session.url or ""


def verify_webhook_signature(payload: bytes, signature: str) -> dict[str, Any]:
    _init()
    settings = get_settings()
    event = stripe.Webhook.construct_event(
        payload=payload,
        sig_header=signature,
        secret=settings.stripe_webhook_secret,
    )
    return event  # type: ignore[return-value]


def plan_from_price(price_id: str) -> str:
    settings = get_settings()
    if price_id == settings.stripe_price_pro_monthly:
        return "pro"
    if price_id == settings.stripe_price_teams_monthly:
        return "teams"
    return "free"
