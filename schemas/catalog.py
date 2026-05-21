from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, model_validator


class CatalogItemCreate(BaseModel):
    name: str
    description: str = ""
    price_cents: int
    type: Literal["product", "service"] = "product"
    sale_unit: Literal["unit", "kg", "g"] = "unit"
    min_fraction_grams: Optional[int] = None

    @model_validator(mode="after")
    def weighable_requires_fraction(self) -> "CatalogItemCreate":
        if self.sale_unit in ("kg", "g") and not self.min_fraction_grams:
            raise ValueError("min_fraction_grams is required for weighable items")
        return self


class CatalogItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price_cents: Optional[int] = None
    type: Optional[Literal["product", "service"]] = None
    sale_unit: Optional[Literal["unit", "kg", "g"]] = None
    min_fraction_grams: Optional[int] = None
    stock_status: Optional[Literal["available", "low", "out"]] = None
    is_active: Optional[bool] = None
