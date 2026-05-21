from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from api.deps import get_owned_tenant
from services.orders import fetch_new_events, get_order, list_orders

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("")
def list_orders_route(
    status: Optional[str] = Query(None),
    tenant: dict = Depends(get_owned_tenant),
) -> list[dict]:
    return list_orders(tenant["id"], status)


@router.get("/stream")
async def orders_stream(tenant: dict = Depends(get_owned_tenant)) -> StreamingResponse:
    async def event_gen():
        while True:
            events = await fetch_new_events(tenant["id"])
            for evt in events:
                yield f"event: {evt['type']}\ndata: {json.dumps(evt['payload'])}\n\n"
            yield ": keep-alive\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.get("/{order_id}")
def get_order_route(
    order_id: str,
    tenant: dict = Depends(get_owned_tenant),
) -> dict:
    order = get_order(tenant["id"], order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order
