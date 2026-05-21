from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel


class OrderListParams(BaseModel):
    status: Optional[Literal["pending", "paid", "cancelled"]] = None
