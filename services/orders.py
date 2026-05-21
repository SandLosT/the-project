from __future__ import annotations

from typing import Optional

from database import get_db


def list_orders(tenant_id: str, status: Optional[str] = None) -> list[dict]:
    db = get_db()
    query = db.table("orders").select("*").eq("tenant_id", tenant_id)
    if status:
        query = query.eq("payment_status", status)
    resp = query.order("created_at", desc=True).limit(50).execute()
    return resp.data or []


def get_order(tenant_id: str, order_id: str) -> Optional[dict]:
    db = get_db()
    resp = (
        db.table("orders")
        .select("*")
        .eq("id", order_id)
        .eq("tenant_id", tenant_id)
        .execute()
    )
    return resp.data[0] if resp.data else None


async def fetch_new_events(tenant_id: str) -> list[dict]:
    """Short-poll unread notifications for the tenant and mark them read."""
    db = get_db()
    resp = (
        db.table("notifications")
        .select("*")
        .eq("tenant_id", tenant_id)
        .is_("read_at", "null")
        .order("created_at")
        .limit(20)
        .execute()
    )
    rows = resp.data or []
    if rows:
        ids = [r["id"] for r in rows]
        from datetime import datetime, timezone
        db.table("notifications").update(
            {"read_at": datetime.now(timezone.utc).isoformat()}
        ).in_("id", ids).execute()
    return [{"type": r.get("type", "notification"), "payload": r.get("payload", {})} for r in rows]
