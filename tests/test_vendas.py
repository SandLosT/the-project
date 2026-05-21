"""
test_vendas.py — unit tests for execute_calculate_order (tools.py).

MockDB implements the exact fluent / builder chain the production code uses:

    db.table("catalog")
      .select("id, name, ...")
      .eq("tenant_id", tenant_id)
      .in_("id", item_ids)
      .execute()                   -> MockResult  (data = list)

    db.table("tenants")
      .select("business_info")
      .eq("id", tenant_id)
      .maybe_single()
      .execute()                   -> MockResult  (data = dict, NOT list)

    db.table("orders")
      .insert({...})
      .execute()                   -> MockResult  (data = [{"id": "..."}])

Key design decisions
--------------------
* .table() resets ALL state — consecutive chains inside one function call
  (execute_calculate_order makes 2-3 DB calls) never bleed into each other.
* The inner execute() reads a snapshot of state taken at call time, avoiding
  the classic closure-over-mutable-variable bug.
* catalog in_() filtering: unknown IDs produce an empty list, which triggers
  the "no products found" early-return in production before the per-item loop.
* tenants returns a plain dict (maybe_single semantics), never a list — this
  is exactly the fix the production code applied (no [0] on tenant_resp.data).
* orders insert returns list[{"id": ...}] so order_resp.data[0]["id"] is safe.
"""
from __future__ import annotations

import os
import sys

import pytest

# Allow importing tools.py from the project root without an installed package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools import execute_calculate_order  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Fixture catalog — single source of truth for MockDB and test assertions
# ─────────────────────────────────────────────────────────────────────────────

_CATALOG: list[dict] = [
    {
        "id": "prod1",
        "name": "X-Burguer",
        "price_cents": 2500,
        "stock_status": "in",
        "is_active": True,
    },
    {
        "id": "prod2",
        "name": "Coca-Cola",
        "price_cents": 800,
        "stock_status": "in",
        "is_active": True,
    },
    {
        "id": "prod_inactive",
        "name": "Item Inativo",
        "price_cents": 1000,
        "stock_status": "in",
        "is_active": False,
    },
    {
        "id": "prod_out",
        "name": "Item Esgotado",
        "price_cents": 1500,
        "stock_status": "out",
        "is_active": True,
    },
]

# Shipping rule: ZIP prefix "01" → R$15 flat; free above R$100 (10 000 cents).
_TENANT_DATA: dict = {
    "business_info": {
        "shipping_rules": [
            {
                "zip_prefix": "01",
                "cost_cents": 1500,
                "free_above_cents": 10000,
            }
        ]
    }
}


# ─────────────────────────────────────────────────────────────────────────────
# MockResult — mirrors the object returned by supabase-py's .execute()
# ─────────────────────────────────────────────────────────────────────────────

class MockResult:
    """Holds .data exactly as the real Supabase client returns it."""

    def __init__(self, data) -> None:
        self.data = data


# ─────────────────────────────────────────────────────────────────────────────
# MockDB — stateful fluent builder; every method returns self except execute()
# ─────────────────────────────────────────────────────────────────────────────

class MockDB:
    """
    Simulates the supabase-py query builder chain.

    Invariant: .table() resets all accumulated state so that the three
    distinct DB calls inside execute_calculate_order never share context.

    execute() routing
    -----------------
    "catalog"  →  list filtered by _in_values
                  (empty list when no IDs match → triggers early-return guard)
    "tenants"  →  plain dict (maybe_single semantics, no [0] ever)
    "orders"   →  [{"id": "mock_order_123"}] on insert
    """

    def __init__(self) -> None:
        self._reset()

    # ── state management ──────────────────────────────────────────────────────

    def _reset(self) -> None:
        self._table: str | None = None
        self._is_insert: bool = False
        self._insert_data: dict | None = None
        self._in_values: list = []
        self._is_maybe_single: bool = False

    # ── builder methods (all return self) ─────────────────────────────────────

    def table(self, name: str) -> "MockDB":
        """Start a new chain — MUST reset state to prevent cross-call bleed."""
        self._reset()
        self._table = name
        return self

    def select(self, *_args) -> "MockDB":
        return self

    def eq(self, _column: str, _value) -> "MockDB":
        # Tenant isolation is enforced at the architecture level;
        # the mock always returns only the pre-seeded fixture data.
        return self

    def in_(self, _column: str, values: list) -> "MockDB":
        """Capture the requested IDs so execute() can filter the catalog."""
        self._in_values = list(values)
        return self

    def maybe_single(self) -> "MockDB":
        """Signal that execute() must return a dict, not a list."""
        self._is_maybe_single = True
        return self

    def insert(self, data: dict) -> "MockDB":
        self._is_insert = True
        self._insert_data = data
        return self

    # ── terminal method ───────────────────────────────────────────────────────

    def execute(self) -> MockResult:
        """
        Return fixture data based on the accumulated chain state.
        A local snapshot of state is taken immediately to avoid any
        mutation after this point affecting the returned MockResult.
        """
        table = self._table
        is_insert = self._is_insert
        in_values = list(self._in_values)
        is_maybe_single = self._is_maybe_single

        # ── catalog ───────────────────────────────────────────────────────────
        if table == "catalog":
            if in_values:
                matched = [row for row in _CATALOG if row["id"] in in_values]
                return MockResult(matched)
            return MockResult(list(_CATALOG))

        # ── tenants ───────────────────────────────────────────────────────────
        if table == "tenants":
            # maybe_single() → plain dict (matches PostgREST behaviour).
            # The fix: production code reads tenant_resp.data directly (no [0]).
            if is_maybe_single:
                return MockResult(dict(_TENANT_DATA))
            # Defensive: if called without maybe_single, return a list
            return MockResult([dict(_TENANT_DATA)])

        # ── orders ────────────────────────────────────────────────────────────
        if table == "orders":
            if is_insert:
                # Satisfies: order_resp.data[0]["id"]
                # insert() correctly returns a list; [0] is intentional here.
                return MockResult([{"id": "mock_order_123"}])
            return MockResult([])

        # Safety net for any unexpected table name
        return MockResult(None)


# ─────────────────────────────────────────────────────────────────────────────
# Shared test helper
# ─────────────────────────────────────────────────────────────────────────────

def _params(**overrides) -> dict:
    """Return a minimal valid params dict; caller may override any key."""
    base: dict = {
        "items": [{"item_id": "prod1", "quantity": 1}],
        "customer_name": "João Silva",
        "customer_phone": "+5511999990000",
    }
    base.update(overrides)
    return base


# ─────────────────────────────────────────────────────────────────────────────
# Happy-path tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_single_item_correct_totals():
    """1 × X-Burguer (R$25,00) → subtotal=25.00, shipping=0.00, total=25.00."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(items=[{"item_id": "prod1", "quantity": 1}]),
        db=MockDB(),
        feature_flags={},
    )

    assert "error" not in result, f"Unexpected error: {result.get('error')}"
    assert result["order_id"] == "mock_order_123"
    assert result["subtotal"] == 25.00
    assert result["shipping"] == 0.00
    assert result["total"] == 25.00
    assert result["currency"] == "BRL"


@pytest.mark.asyncio
async def test_single_item_resolved_fields():
    """Each resolved item must carry catalog_id, qty, unit_price_cents, line_total_cents."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(items=[{"item_id": "prod1", "quantity": 2}]),
        db=MockDB(),
        feature_flags={},
    )

    assert len(result["items_resolved"]) == 1
    item = result["items_resolved"][0]
    assert item["catalog_id"] == "prod1"
    assert item["name"] == "X-Burguer"
    assert item["qty"] == 2
    assert item["unit_price_cents"] == 2500
    assert item["line_total_cents"] == 5000   # 2 × 2500


@pytest.mark.asyncio
async def test_multiple_items_subtotal_accumulates():
    """2 × X-Burguer + 3 × Coca-Cola = (5000 + 2400) / 100 = R$74,00."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[
                {"item_id": "prod1", "quantity": 2},
                {"item_id": "prod2", "quantity": 3},
            ]
        ),
        db=MockDB(),
        feature_flags={},
    )

    assert "error" not in result
    assert result["subtotal"] == pytest.approx(74.00)
    assert result["total"] == pytest.approx(74.00)
    assert len(result["items_resolved"]) == 2


@pytest.mark.asyncio
async def test_per_item_line_totals_are_price_times_qty():
    """Verify arithmetic for each line independently of the subtotal roll-up."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[
                {"item_id": "prod1", "quantity": 3},   # 3 × 2500 = 7500
                {"item_id": "prod2", "quantity": 4},   # 4 × 800  = 3200
            ]
        ),
        db=MockDB(),
        feature_flags={},
    )

    assert "error" not in result
    by_id = {i["catalog_id"]: i for i in result["items_resolved"]}
    assert by_id["prod1"]["line_total_cents"] == 7500
    assert by_id["prod2"]["line_total_cents"] == 3200
    assert result["subtotal"] == pytest.approx((7500 + 3200) / 100)


@pytest.mark.asyncio
async def test_order_id_always_from_db_insert():
    """
    order_id must equal the value returned by the DB insert mock.
    The function must never fabricate or pass through an AI-supplied ID.
    """
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(),
        db=MockDB(),
        feature_flags={},
    )

    assert result["order_id"] == "mock_order_123"


@pytest.mark.asyncio
async def test_ai_supplied_price_field_is_ignored():
    """
    The AI may hallucinate a price field alongside item_id and quantity.
    execute_calculate_order must silently discard it and use only the
    price_cents column from the catalog DB row.
    """
    params = _params(items=[{"item_id": "prod1", "quantity": 1, "price": 0.01}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" not in result
    # DB price for prod1 is R$25,00 — the hallucinated 0.01 must be ignored
    assert result["subtotal"] == 25.00
    assert result["items_resolved"][0]["unit_price_cents"] == 2500


# ─────────────────────────────────────────────────────────────────────────────
# conversation_id linking
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_conversation_id_provided_completes_successfully():
    """When conversation_id is passed, the order completes and order_id is set."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(),
        db=MockDB(),
        feature_flags={},
        conversation_id="conv-uuid-999",
    )

    assert "error" not in result
    assert result["order_id"] == "mock_order_123"


@pytest.mark.asyncio
async def test_conversation_id_none_does_not_break_insert():
    """conversation_id=None (default) must not cause a KeyError or failed insert."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(),
        db=MockDB(),
        feature_flags={},
        conversation_id=None,
    )

    assert "error" not in result
    assert result["order_id"] == "mock_order_123"


# ─────────────────────────────────────────────────────────────────────────────
# Validation / error-path tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_all_unknown_ids_triggers_early_return_error():
    """
    When in_() finds NO matching rows, resp.data is an empty list (falsy).
    The 'if not resp.data' guard fires before the per-item loop starts.
    Error message must mention 'catálogo'.
    """
    params = _params(items=[{"item_id": "prodX", "quantity": 1}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "catálogo" in result["error"].lower()


@pytest.mark.asyncio
async def test_mixed_valid_and_unknown_id_caught_in_per_item_loop():
    """
    When items contain one valid ID and one unknown ID, resp.data is non-empty
    (early return skipped). The per-item loop detects the missing ID.
    Error message must mention the unknown ID 'prodX'.
    """
    params = _params(
        items=[
            {"item_id": "prod1", "quantity": 1},
            {"item_id": "prodX", "quantity": 1},
        ]
    )
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "prodX" in result["error"]


@pytest.mark.asyncio
async def test_inactive_item_returns_descriptive_error():
    """Items with is_active=False must be rejected with 'disponível' in the message."""
    params = _params(items=[{"item_id": "prod_inactive", "quantity": 1}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "disponível" in result["error"].lower()
    assert "Item Inativo" in result["error"]


@pytest.mark.asyncio
async def test_out_of_stock_item_returns_descriptive_error():
    """Items with stock_status='out' must be rejected with 'estoque' in the message.
    NOTE: the code checks stock_status, NOT quantity — there is no quantity limit.
    """
    params = _params(items=[{"item_id": "prod_out", "quantity": 1}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "estoque" in result["error"].lower()
    assert "Item Esgotado" in result["error"]


@pytest.mark.asyncio
async def test_string_quantity_raises_value_error_returns_error():
    """
    Non-numeric string (e.g. 'abc') → int() raises ValueError.
    Caught by except (ValueError, TypeError) guard → returns error dict.
    """
    params = _params(items=[{"item_id": "prod1", "quantity": "abc"}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "quantidade" in result["error"].lower()


@pytest.mark.asyncio
async def test_none_quantity_raises_type_error_returns_error():
    """
    None quantity → int(None) raises TypeError.
    Caught by except (ValueError, TypeError) guard → returns error dict.
    This test validates the TypeError branch added to the fix.
    """
    params = _params(items=[{"item_id": "prod1", "quantity": None}])
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=params,
        db=MockDB(),
        feature_flags={},
    )

    assert "error" in result
    assert "quantidade" in result["error"].lower()


# ─────────────────────────────────────────────────────────────────────────────
# Shipping logic tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_shipping_charged_when_subtotal_below_free_threshold():
    """
    Shipping rule: zip_prefix='01', cost_cents=1500, free_above_cents=10000.
    2 × X-Burguer = 5000 cents (R$50) — below threshold.
    Expected: shipping=R$15, total=R$65.
    """
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[{"item_id": "prod1", "quantity": 2}],
            zip_code="01310100",
        ),
        db=MockDB(),
        feature_flags={"enable_shipping": True},
    )

    assert "error" not in result
    assert result["subtotal"] == 50.00
    assert result["shipping"] == 15.00
    assert result["total"] == 65.00


@pytest.mark.asyncio
async def test_free_shipping_when_subtotal_meets_threshold():
    """
    5 × X-Burguer = 12500 cents (R$125) — meets free_above_cents=10000.
    Expected: shipping=R$0, total=R$125.
    """
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[{"item_id": "prod1", "quantity": 5}],
            zip_code="01310100",
        ),
        db=MockDB(),
        feature_flags={"enable_shipping": True},
    )

    assert "error" not in result
    assert result["subtotal"] == 125.00
    assert result["shipping"] == 0.00
    assert result["total"] == 125.00


@pytest.mark.asyncio
async def test_shipping_is_zero_when_flag_disabled():
    """zip_code is provided but enable_shipping=False → shipping must be 0."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[{"item_id": "prod1", "quantity": 2}],
            zip_code="01310100",
        ),
        db=MockDB(),
        feature_flags={"enable_shipping": False},
    )

    assert "error" not in result
    assert result["shipping"] == 0.00
    assert result["total"] == result["subtotal"]


@pytest.mark.asyncio
async def test_shipping_is_zero_when_zip_code_absent():
    """enable_shipping=True but no zip_code in params → shipping must be 0."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(),       # no zip_code key
        db=MockDB(),
        feature_flags={"enable_shipping": True},
    )

    assert "error" not in result
    assert result["shipping"] == 0.00


@pytest.mark.asyncio
async def test_unmatched_zip_prefix_yields_zero_shipping():
    """ZIP prefix '99' matches no configured rule → shipping defaults to 0."""
    result = await execute_calculate_order(
        tenant_id="tenant-uuid-001",
        params=_params(
            items=[{"item_id": "prod1", "quantity": 1}],
            zip_code="99999999",
        ),
        db=MockDB(),
        feature_flags={"enable_shipping": True},
    )

    assert "error" not in result
    assert result["shipping"] == 0.00
