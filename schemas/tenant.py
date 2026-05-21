from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel


class CatalogItemIn(BaseModel):
    name: str
    description: str = ""
    price_cents: int
    type: Literal["product", "service"] = "product"
    sale_unit: Literal["unit", "kg", "g"] = "unit"
    min_fraction_grams: Optional[int] = None


class TenantCreate(BaseModel):
    business_name: str
    slug: str
    business_category: str = ""
    whatsapp_phone: str = ""
    ai_name: str
    tone: Literal["formal", "friendly", "casual", "playful"] = "friendly"
    system_prompt: str = ""
    feature_flags: dict = {}
    catalog: list[CatalogItemIn] = []


class TenantUpdate(BaseModel):
    display_name: Optional[str] = None
    ai_config: Optional[dict] = None
    business_info: Optional[dict] = None
    feature_flags: Optional[dict] = None
