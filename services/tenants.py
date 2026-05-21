from __future__ import annotations

import uuid
from typing import Any

from database import get_db
from schemas.tenant import TenantCreate, TenantUpdate

_TONE_TO_PERSONALITY = {
    "formal":   "formal, profissional e preciso",
    "friendly": "amigável, caloroso e acessível",
    "casual":   "descontraído e próximo, com linguagem informal",
    "playful":  "divertido, leve e com personalidade marcante",
}


def _build_business_info(category: str, whatsapp_phone: str) -> dict:
    return {
        "address": None,
        "hours": {},
        "faq": [],
        "shipping_rules": [],
        "slot_duration_min": 30,
        "category": category,
        "whatsapp_phone": whatsapp_phone,
    }


def provision_tenant(owner_id: str, body: TenantCreate) -> dict:
    """Create tenant + seed catalog in one transaction-like sequence.
    Returns the created tenant dict."""
    db = get_db()

    # Synthesize a unique sandbox phone_id (real value lands at Meta provisioning)
    phone_digits = "".join(c for c in body.whatsapp_phone if c.isdigit())
    sandbox_phone_id = (
        f"sandbox_{phone_digits or 'na'}_{owner_id[:8]}_{uuid.uuid4().hex[:8]}"
    )

    tenant_payload: dict[str, Any] = {
        "owner_id":          owner_id,
        "slug":              body.slug,
        "display_name":      body.business_name.strip(),
        "whatsapp_phone_id": sandbox_phone_id,
        "status":            "active",
        "ai_config": {
            "name":          body.ai_name.strip(),
            "personality":   _TONE_TO_PERSONALITY.get(body.tone, _TONE_TO_PERSONALITY["friendly"]),
            "system_prompt": body.system_prompt.strip(),
        },
        "business_info": _build_business_info(body.business_category, body.whatsapp_phone),
        "feature_flags":  body.feature_flags,
        "payment_config": {},
    }

    resp = db.table("tenants").insert(tenant_payload).select("id").execute()
    if not resp.data:
        raise RuntimeError("Failed to create tenant")
    tenant = resp.data[0]
    tenant_id = tenant["id"]

    valid_items = [item for item in body.catalog if item.name.strip()]
    if valid_items:
        catalog_payload = [
            {
                "tenant_id":          tenant_id,
                "name":               item.name.strip(),
                "description":        item.description.strip(),
                "price_cents":        item.price_cents,
                "type":               item.type,
                "sale_unit":          item.sale_unit,
                "min_fraction_grams": item.min_fraction_grams,
                "stock_status":       "available",
                "is_active":          True,
            }
            for item in valid_items
        ]
        db.table("catalog").insert(catalog_payload).execute()

    return tenant


def update_tenant(tenant_id: str, body: TenantUpdate) -> dict:
    db = get_db()
    patch: dict[str, Any] = {}
    if body.display_name is not None:
        patch["display_name"] = body.display_name
    if body.ai_config is not None:
        patch["ai_config"] = body.ai_config
    if body.business_info is not None:
        patch["business_info"] = body.business_info
    if body.feature_flags is not None:
        patch["feature_flags"] = body.feature_flags
    resp = db.table("tenants").update(patch).eq("id", tenant_id).execute()
    return resp.data[0] if resp.data else {}
