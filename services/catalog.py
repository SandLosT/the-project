from __future__ import annotations

from typing import Any

from database import get_db
from schemas.catalog import CatalogItemCreate, CatalogItemUpdate


def list_catalog(tenant_id: str) -> list[dict]:
    db = get_db()
    resp = (
        db.table("catalog")
        .select("*")
        .eq("tenant_id", tenant_id)
        .order("name")
        .execute()
    )
    return resp.data or []


def create_catalog_item(tenant_id: str, body: CatalogItemCreate) -> dict:
    db = get_db()
    payload: dict[str, Any] = {
        "tenant_id":          tenant_id,
        "name":               body.name.strip(),
        "description":        body.description.strip(),
        "price_cents":        body.price_cents,
        "type":               body.type,
        "sale_unit":          body.sale_unit,
        "min_fraction_grams": body.min_fraction_grams,
        "stock_status":       "available",
        "is_active":          True,
    }
    resp = db.table("catalog").insert(payload).execute()
    return resp.data[0] if resp.data else {}


def update_catalog_item(tenant_id: str, item_id: str, body: CatalogItemUpdate) -> dict:
    db = get_db()
    # Verify ownership before writing
    check = (
        db.table("catalog")
        .select("id")
        .eq("id", item_id)
        .eq("tenant_id", tenant_id)
        .execute()
    )
    if not check.data:
        return {}
    patch: dict[str, Any] = {
        k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None
    }
    resp = db.table("catalog").update(patch).eq("id", item_id).execute()
    return resp.data[0] if resp.data else {}


def soft_delete_catalog_item(tenant_id: str, item_id: str) -> bool:
    db = get_db()
    check = (
        db.table("catalog")
        .select("id")
        .eq("id", item_id)
        .eq("tenant_id", tenant_id)
        .execute()
    )
    if not check.data:
        return False
    db.table("catalog").update({"is_active": False}).eq("id", item_id).execute()
    return True
