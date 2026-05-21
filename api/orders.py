from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from api.deps import get_owned_tenant
from services.orders import fetch_new_events, get_order, list_orders

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("")
def list_orders_route(
    payment_status: Optional[str] = Query(None, alias="status"),
    tenant: dict = Depends(get_owned_tenant),
) -> list[dict]:
    return list_orders(tenant["id"], payment_status)


# /stream MUST be declared before /{order_id} so FastAPI doesn't treat the
# literal "stream" as a path parameter value.
@router.get("/stream")
async def orders_stream(
    request: Request,
    tenant: dict = Depends(get_owned_tenant),
) -> StreamingResponse:
    """Server-Sent Events feed of payment/order/appointment events for this tenant.

    Use fetch-based SSE on the client (e.g. @microsoft/fetch-event-source) to
    send the Authorization header — the native EventSource API cannot set headers.
    """
    async def event_gen():
        while True:
            if await request.is_disconnected():
                break
            try:
                events = await fetch_new_events(tenant["id"])
            except Exception:
                yield ": error\n\n"
                await asyncio.sleep(5)
                continue
            for evt in events:
                yield f"event: {evt['type']}\ndata: {json.dumps(evt['payload'], ensure_ascii=False)}\n\n"
            yield ": keep-alive\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",    # prevent nginx from buffering SSE
        },
    )


@router.get("/{order_id}")
def get_order_route(
    order_id: str,
    tenant: dict = Depends(get_owned_tenant),
) -> dict:
    order = get_order(tenant["id"], order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order
