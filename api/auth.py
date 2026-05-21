from __future__ import annotations

from fastapi import APIRouter, Depends

from api.deps import get_current_user
from database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/session")
def get_session(user: dict = Depends(get_current_user)) -> dict:
    """Return current user info and whether they have an existing tenant."""
    db = get_db()
    resp = (
        db.table("tenants")
        .select("id")
        .eq("owner_id", user["id"])
        .limit(1)
        .execute()
    )
    tenant = resp.data[0] if resp.data else None
    return {
        "user":       {"id": user["id"], "email": user["email"]},
        "has_tenant": tenant is not None,
        "tenant_id":  tenant["id"] if tenant else None,
    }
