from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from api.deps import get_owned_tenant
from schemas.catalog import CatalogItemCreate, CatalogItemUpdate
from services.catalog import (
    create_catalog_item,
    list_catalog,
    soft_delete_catalog_item,
    update_catalog_item,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


def _fmt_price(price_cents: int, sale_unit: str) -> str:
    brl = price_cents / 100
    label = "/kg" if sale_unit in ("kg", "g") else ""
    return f"R$ {brl:,.2f}{label}".replace(",", "X").replace(".", ",").replace("X", ".")


@router.get("")
def list_items(tenant: dict = Depends(get_owned_tenant)) -> list[dict]:
    items = list_catalog(tenant["id"])
    for item in items:
        item["price_display"] = _fmt_price(item.get("price_cents", 0), item.get("sale_unit", "unit"))
    return items


@router.post("", status_code=status.HTTP_201_CREATED)
def create_item(
    body: CatalogItemCreate,
    tenant: dict = Depends(get_owned_tenant),
) -> dict:
    item = create_catalog_item(tenant["id"], body)
    item["price_display"] = _fmt_price(item.get("price_cents", 0), item.get("sale_unit", "unit"))
    return item


@router.patch("/{item_id}")
def update_item(
    item_id: str,
    body: CatalogItemUpdate,
    tenant: dict = Depends(get_owned_tenant),
) -> dict:
    updated = update_catalog_item(tenant["id"], item_id, body)
    if not updated:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    updated["price_display"] = _fmt_price(updated.get("price_cents", 0), updated.get("sale_unit", "unit"))
    return updated


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: str,
    tenant: dict = Depends(get_owned_tenant),
) -> None:
    ok = soft_delete_catalog_item(tenant["id"], item_id)
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
