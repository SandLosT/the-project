from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from api.deps import get_current_user, get_owned_tenant
from schemas.tenant import TenantCreate, TenantUpdate
from services.tenants import provision_tenant, update_tenant

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_tenant(
    body: TenantCreate,
    user: dict = Depends(get_current_user),
) -> dict:
    """Provision a new tenant + seed catalog. All normalization happens server-side."""
    from database import get_db
    # Prevent duplicate tenants for the same owner
    db = get_db()
    existing = db.table("tenants").select("id").eq("owner_id", user["id"]).execute()
    if existing.data:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tenant already exists for this user")
    try:
        tenant = provision_tenant(owner_id=user["id"], body=body)
    except Exception as exc:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, str(exc))
    return {"tenant_id": tenant["id"]}


@router.get("/me")
def get_my_tenant(tenant: dict = Depends(get_owned_tenant)) -> dict:
    return tenant


@router.patch("/me")
def update_my_tenant(
    body: TenantUpdate,
    tenant: dict = Depends(get_owned_tenant),
) -> dict:
    updated = update_tenant(tenant_id=tenant["id"], body=body)
    return updated
