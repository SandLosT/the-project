from __future__ import annotations

from fastapi import Depends, Header, HTTPException

from database import get_db


def get_current_user(authorization: str = Header(...)) -> dict:
    """Validate the Supabase JWT by delegating to Supabase auth.get_user()."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing bearer token")
    token = authorization.split(" ", 1)[1]
    db = get_db()
    try:
        resp = db.auth.get_user(token)
    except Exception:
        raise HTTPException(401, "Invalid or expired session")
    if not resp or not resp.user:
        raise HTTPException(401, "Invalid or expired session")
    return {"id": resp.user.id, "email": resp.user.email}


def get_owned_tenant(
    user: dict = Depends(get_current_user),
) -> dict:
    """Load the caller's tenant, proving ownership server-side.
    Never trusts a tenant_id sent by the client."""
    db = get_db()
    resp = (
        db.table("tenants")
        .select("*")
        .eq("owner_id", user["id"])
        .limit(1)
        .execute()
    )
    if not resp.data:
        raise HTTPException(404, "No tenant for this user")
    return resp.data[0]
