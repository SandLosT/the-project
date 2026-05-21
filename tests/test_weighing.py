"""
test_weighing.py — unit tests for services/weighing.py and the
weighable path inside execute_calculate_order (tools.py).

Acceptance checks from REFRACTORING_PLAN.md §3.3:
  ✓ "quero 2,5kg de alcatra" at R$59,90/kg  → R$149,75 exactly
  ✓ sub-minimum requests are rejected
  ✓ fraction snapping
  ✓ rounding edges (no float drift)
  ✓ integration with execute_calculate_order via MockDB
"""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.weighing import (  # noqa: E402
    normalize_to_grams,
    parse_quantity_pt,
    snap_to_fraction,
    weighable_line_cents,
)
from tools import execute_calculate_order  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# parse_quantity_pt
# ─────────────────────────────────────────────────────────────────────────────

class TestParseQuantityPt:
    def test_grams_integer(self):
        assert parse_quantity_pt("quero 300g de tomate") == {"grams": 300}

    def test_kg_decimal_comma(self):
        assert parse_quantity_pt("me vê 2,5kg de alcatra") == {"grams": 2500}

    def test_kg_whole(self):
        assert parse_quantity_pt("1kg de farinha") == {"grams": 1000}

    def test_grama_full_word(self):
        assert parse_quantity_pt("500 gramas de queijo") == {"grams": 500}

    def test_quilo_full_word(self):
        assert parse_quantity_pt("2 quilos de carne") == {"grams": 2000}

    def test_no_weight_returns_none(self):
        assert parse_quantity_pt("quero 2 refrigerantes") is None

    def test_empty_string_returns_none(self):
        assert parse_quantity_pt("") is None

    def test_rounds_fractional_grams(self):
        # Python 3 banker's rounding: round(0.5) == 0 (rounds to nearest even)
        result = parse_quantity_pt("0,5g de especiaria")
        assert result == {"grams": 0}

    def test_decimal_kg_with_dot(self):
        # Some users may type in pt-BR text with dot (unusual but possible)
        result = parse_quantity_pt("1.5kg de carne")
        assert result == {"grams": 1500}


# ─────────────────────────────────────────────────────────────────────────────
# normalize_to_grams
# ─────────────────────────────────────────────────────────────────────────────

class TestNormalizeToGrams:
    def test_grams_passthrough(self):
        assert normalize_to_grams(300, "g") == 300

    def test_kg_to_grams(self):
        assert normalize_to_grams(2.5, "kg") == 2500

    def test_kg_whole(self):
        assert normalize_to_grams(1, "kg") == 1000

    def test_fractional_grams_rounded(self):
        assert normalize_to_grams(299.6, "g") == 300

    def test_unit_raises(self):
        with pytest.raises(ValueError, match="not weighable"):
            normalize_to_grams(3, "unit")

    def test_unknown_unit_raises(self):
        with pytest.raises(ValueError):
            normalize_to_grams(1, "lb")


# ─────────────────────────────────────────────────────────────────────────────
# snap_to_fraction
# ─────────────────────────────────────────────────────────────────────────────

class TestSnapToFraction:
    def test_exact_multiple_unchanged(self):
        assert snap_to_fraction(300, 100) == 300

    def test_rounds_down_to_nearest_fraction(self):
        assert snap_to_fraction(349, 100) == 300

    def test_rounds_down_to_nearest_fraction_50g(self):
        assert snap_to_fraction(175, 50) == 150

    def test_below_minimum_raises(self):
        with pytest.raises(ValueError, match="mínima"):
            snap_to_fraction(50, 100)

    def test_exactly_minimum_allowed(self):
        assert snap_to_fraction(100, 100) == 100

    def test_large_amount(self):
        assert snap_to_fraction(2499, 500) == 2000


# ─────────────────────────────────────────────────────────────────────────────
# weighable_line_cents
# ─────────────────────────────────────────────────────────────────────────────

class TestWeighableLineCents:
    def test_plan_acceptance_check(self):
        """2,5 kg of alcatra at R$59,90/kg → R$149,75 exactly."""
        price_per_kg_cents = 5990   # R$59,90
        grams = 2500                # 2,5 kg
        result = weighable_line_cents(grams, price_per_kg_cents)
        assert result == 14975      # R$149,75

    def test_300g_tomate_at_9brl_kg(self):
        """300 g of tomate at R$9,00/kg → R$2,70."""
        result = weighable_line_cents(300, 900)
        assert result == 270

    def test_1kg_exact(self):
        """1 kg at R$10,00/kg → R$10,00."""
        assert weighable_line_cents(1000, 1000) == 1000

    def test_rounding_half_cent_rounds_to_nearest(self):
        """1 g at R$1,00/kg = 0.001 BRL = 0.1 cents → rounds to 0."""
        assert weighable_line_cents(1, 100) == 0

    def test_rounding_up(self):
        """500 g at R$1,99/kg = 0.995 BRL = 99.5 cents → rounds to 100."""
        result = weighable_line_cents(500, 199)
        assert result == 100


# ─────────────────────────────────────────────────────────────────────────────
# Integration: execute_calculate_order with weighable items
# ─────────────────────────────────────────────────────────────────────────────

_WEIGHABLE_CATALOG: list[dict] = [
    {
        "id": "alcatra",
        "name": "Alcatra",
        "price_cents": 5990,        # R$59,90/kg
        "stock_status": "in",
        "is_active": True,
        "sale_unit": "kg",
        "min_fraction_grams": 100,
    },
    {
        "id": "tomate",
        "name": "Tomate",
        "price_cents": 900,         # R$9,00/kg
        "stock_status": "in",
        "is_active": True,
        "sale_unit": "kg",
        "min_fraction_grams": 100,
    },
    {
        "id": "refrigerante",
        "name": "Refrigerante",
        "price_cents": 600,         # R$6,00/unit
        "stock_status": "in",
        "is_active": True,
        "sale_unit": "unit",
        "min_fraction_grams": None,
    },
]

_WEIGHABLE_TENANT: dict = {"business_info": {"shipping_rules": []}}


class MockResult:
    def __init__(self, data) -> None:
        self.data = data


class MockDB:
    def __init__(self) -> None:
        self._reset()

    def _reset(self):
        self._table = None
        self._is_insert = False
        self._in_values: list = []
        self._is_maybe_single = False

    def table(self, name: str) -> "MockDB":
        self._reset()
        self._table = name
        return self

    def select(self, *_) -> "MockDB":
        return self

    def eq(self, *_) -> "MockDB":
        return self

    def in_(self, _col: str, values: list) -> "MockDB":
        self._in_values = list(values)
        return self

    def maybe_single(self) -> "MockDB":
        self._is_maybe_single = True
        return self

    def insert(self, _data) -> "MockDB":
        self._is_insert = True
        return self

    def execute(self) -> MockResult:
        table = self._table
        in_values = list(self._in_values)
        is_insert = self._is_insert
        is_maybe_single = self._is_maybe_single

        if table == "catalog":
            if in_values:
                matched = [r for r in _WEIGHABLE_CATALOG if r["id"] in in_values]
                return MockResult(matched)
            return MockResult(list(_WEIGHABLE_CATALOG))

        if table == "tenants":
            if is_maybe_single:
                return MockResult(dict(_WEIGHABLE_TENANT))
            return MockResult([dict(_WEIGHABLE_TENANT)])

        if table == "orders" and is_insert:
            return MockResult([{"id": "order-weighable-001"}])

        return MockResult([])


def _params(**kw) -> dict:
    base = {"customer_name": "Maria", "customer_phone": "+5511999990000"}
    base.update(kw)
    return base


@pytest.mark.asyncio
async def test_alcatra_2500g_plan_acceptance():
    """PLAN ACCEPTANCE: 2,5 kg alcatra @ R$59,90/kg → total exactly R$149,75."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[{"item_id": "alcatra", "quantity": 2.5, "unit": "kg"}]),
        MockDB(),
        {},
    )
    assert "error" not in result, result.get("error")
    assert result["total"] == pytest.approx(149.75)
    item = result["items_resolved"][0]
    assert item["sale_unit"] == "kg"
    assert item["grams"] == 2500
    assert item["line_total_cents"] == 14975


@pytest.mark.asyncio
async def test_tomate_300g():
    """300 g of tomate at R$9,00/kg → R$2,70."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[{"item_id": "tomate", "quantity": 300, "unit": "g"}]),
        MockDB(),
        {},
    )
    assert "error" not in result
    assert result["total"] == pytest.approx(2.70)
    assert result["items_resolved"][0]["grams"] == 300


@pytest.mark.asyncio
async def test_sub_minimum_rejected():
    """Request below min_fraction_grams (100 g) must be rejected."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[{"item_id": "tomate", "quantity": 50, "unit": "g"}]),
        MockDB(),
        {},
    )
    assert "error" in result
    assert "mínima" in result["error"].lower() or "50" in result["error"]


@pytest.mark.asyncio
async def test_fraction_snapping():
    """349 g rounds DOWN to 300 g (nearest 100 g multiple)."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[{"item_id": "tomate", "quantity": 349, "unit": "g"}]),
        MockDB(),
        {},
    )
    assert "error" not in result
    assert result["items_resolved"][0]["grams"] == 300


@pytest.mark.asyncio
async def test_mixed_weighable_and_unit():
    """300 g tomate (R$2,70) + 2 refrigerantes (R$12,00) → R$14,70."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[
            {"item_id": "tomate",       "quantity": 300, "unit": "g"},
            {"item_id": "refrigerante", "quantity": 2,   "unit": "unit"},
        ]),
        MockDB(),
        {},
    )
    assert "error" not in result
    assert result["total"] == pytest.approx(14.70)
    by_id = {i["catalog_id"]: i for i in result["items_resolved"]}
    assert by_id["tomate"]["grams"] == 300
    assert by_id["refrigerante"]["qty"] == 2
    assert by_id["refrigerante"]["sale_unit"] == "unit"


@pytest.mark.asyncio
async def test_unit_item_unaffected_by_weighing():
    """Unit items still use integer price × qty arithmetic."""
    result = await execute_calculate_order(
        "t1",
        _params(items=[{"item_id": "refrigerante", "quantity": 3}]),
        MockDB(),
        {},
    )
    assert "error" not in result
    assert result["total"] == pytest.approx(18.00)   # 3 × R$6,00
    item = result["items_resolved"][0]
    assert item["qty"] == 3
    assert item["unit_price_cents"] == 600
    assert item["line_total_cents"] == 1800
