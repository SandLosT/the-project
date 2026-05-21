"""
test_agenda.py — full coverage for every executor in tools.py except
execute_calculate_order (covered by test_vendas.py).

Executors tested
----------------
  execute_get_catalog
  execute_check_availability
  execute_book_appointment
  execute_generate_checkout
  execute_calculate_shipping
  execute_human_handoff

MockDB design
-------------
A single shared MockDB class supports the complete fluent chain used by
production code:

    db.table(name)
      .select(*args) | .insert(data) | .update(data)
      .eq(col, val) ...
      .gte(col, val) / .lt(col, val)
      .in_(col, values)
      .maybe_single()
      .execute()  -> MockResult

State is fully reset on every .table() call so consecutive DB calls
inside the same executor function never bleed into each other.

Data routing in execute():
  • .update() chain      → MockResult(None)       (callers never check result)
  • .insert() chain      → insert_responses[table] (list, may be empty)
  • .select() + maybe_single → responses[table]   (dict or None)
  • .select() regular        → responses[table]   (list)
  • responses[table] = Exception instance  → that exception is raised,
    letting us simulate DB failures.

Important dates
---------------
Today is 2026-05-15.  All check_availability tests use 2027 dates so
they clear the "past date" guard.  2027-03-01 is a Monday (verified:
Jan-1-2027 is a Friday = weekday 4; +59 days to Mar-1 → weekday 0).
2027-03-02 is a Tuesday (no business hours configured → business closed).
"""
from __future__ import annotations

import os
import sys
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools import (  # noqa: E402
    execute_get_catalog,
    execute_check_availability,
    execute_book_appointment,
    execute_generate_checkout,
    execute_calculate_shipping,
    execute_human_handoff,
    _catalog_cache,
)


# ─────────────────────────────────────────────────────────────────────────────
# Shared fixture data
# ─────────────────────────────────────────────────────────────────────────────

# Two catalog rows with all fields execute_get_catalog reads
_CATALOG_ROWS: list[dict] = [
    {
        "id": "cat-uuid-001",
        "name": "X-Burguer",
        "description": "Artesanal 180g",
        "type": "product",
        "price_cents": 2500,
        "stock_status": "in",
        "is_active": True,
        "metadata": {"calories": 450},
    },
    {
        "id": "cat-uuid-002",
        "name": "Coca-Cola",
        "description": None,       # optional — gets coerced to ""
        "type": "product",
        "price_cents": 800,
        "stock_status": "in",
        "is_active": True,
        "metadata": None,           # optional — gets coerced to {}
    },
]

# Business hours for Monday only; slot = 60 min → slots 09:00, 10:00, 11:00
_TENANT_AGENDA: dict = {
    "business_info": {
        "slot_duration_min": 60,
        "hours": {
            "monday": {"open": "09:00", "close": "12:00"},
            # tuesday..sunday intentionally absent → business closed
        },
    }
}

# One booked appointment at 09:00 on 2027-03-01 (Monday)
_BOOKED_09: dict = {
    "scheduled_at": "2027-03-01T09:00:00+00:00",
    "duration_min": 60,
}

# Order and tenant fixture for generate_checkout
_MOCK_ORDER: dict = {
    "id": "order-uuid-001",
    "total_cents": 5000,
    "items": [{"name": "X-Burguer", "qty": 2, "unit_price_cents": 2500}],
    "customer_info": {"name": "João Silva", "phone": "+5511999990000"},
}
_MOCK_TENANT_PAYMENT: dict = {
    "payment_config": {"mp_access_token": "TEST-mp-token-12345"},
    "display_name": "Hamburgueria do João",
}

# Tenant fixture for shipping
_TENANT_SHIPPING: dict = {
    "business_info": {
        "shipping_rules": [
            {"zip_prefix": "01", "cost_cents": 1500, "free_above_cents": 10000}
        ]
    }
}


# ─────────────────────────────────────────────────────────────────────────────
# MockResult — mirrors supabase-py APIResponse.data
# ─────────────────────────────────────────────────────────────────────────────

class MockResult:
    def __init__(self, data) -> None:
        self.data = data


# ─────────────────────────────────────────────────────────────────────────────
# MockDB — stateful fluent builder
# ─────────────────────────────────────────────────────────────────────────────

class MockDB:
    """
    Shared fluent-builder mock covering every chain pattern in tools.py.

    Parameters
    ----------
    responses : dict[str, any]
        Keyed by table name.  Value is returned by execute() for SELECT chains.
        • dict  → returned as-is for both maybe_single and plain select
        • list  → returned as-is for plain select; for maybe_single, [0] is
                   returned (or None if empty)
        • Exception instance → that exception is raised inside execute()
        • None (or missing) → MockResult(None) for maybe_single,
                              MockResult([]) for plain select
    insert_responses : dict[str, any]
        Keyed by table name.  Value is returned by execute() for INSERT chains.
        Typically a list[dict] so callers can do .data[0]["id"].
    """

    def __init__(
        self,
        responses: dict | None = None,
        insert_responses: dict | None = None,
    ) -> None:
        self._responses: dict = responses or {}
        self._insert_responses: dict = insert_responses or {}
        self._reset()

    # ── state management ──────────────────────────────────────────────────────

    def _reset(self) -> None:
        self._table: str | None = None
        self._is_insert: bool = False
        self._is_update: bool = False
        self._is_maybe_single: bool = False

    # ── builder methods ───────────────────────────────────────────────────────

    def table(self, name: str) -> "MockDB":
        """Reset state completely before each new chain."""
        self._reset()
        self._table = name
        return self

    def select(self, *_args) -> "MockDB":
        return self

    def eq(self, *_args) -> "MockDB":
        return self

    def in_(self, *_args) -> "MockDB":
        return self

    def gte(self, *_args) -> "MockDB":
        """Range filter used by appointments query — pass-through."""
        return self

    def lt(self, *_args) -> "MockDB":
        """Range filter used by appointments query — pass-through."""
        return self

    def maybe_single(self) -> "MockDB":
        """Signal that execute() should return a single dict, not a list."""
        self._is_maybe_single = True
        return self

    def insert(self, _data: dict) -> "MockDB":
        self._is_insert = True
        return self

    def update(self, _data: dict) -> "MockDB":
        """Used by generate_checkout (orders) and human_handoff (conversations)."""
        self._is_update = True
        return self

    # ── terminal ─────────────────────────────────────────────────────────────

    def execute(self) -> MockResult:
        # Snapshot state so any further chain calls can't mutate what we read
        table = self._table
        is_insert = self._is_insert
        is_update = self._is_update
        is_maybe_single = self._is_maybe_single

        # UPDATE — callers never inspect the return value
        if is_update:
            return MockResult(None)

        # INSERT — use insert_responses dict
        if is_insert:
            data = self._insert_responses.get(table)
            if isinstance(data, Exception):
                raise data
            return MockResult(data if data is not None else [])

        # SELECT — use responses dict
        data = self._responses.get(table)
        if isinstance(data, Exception):
            raise data

        if is_maybe_single:
            # PostgREST .maybe_single() → plain dict or None, never a list
            if isinstance(data, list):
                return MockResult(data[0] if data else None)
            return MockResult(data)

        # Plain select → list (None treated as empty)
        return MockResult(data if data is not None else [])


# ─────────────────────────────────────────────────────────────────────────────
# execute_get_catalog
# ─────────────────────────────────────────────────────────────────────────────

class TestGetCatalog:

    @pytest.mark.asyncio
    async def test_success_returns_items_list(self):
        """Happy path: two active rows → list with correctly mapped fields."""
        db = MockDB(responses={"catalog": _CATALOG_ROWS})
        result = await execute_get_catalog("tenant-uuid-001", db)

        assert isinstance(result, dict), "Expected dict, got string error"
        assert "items" in result
        items = result["items"]
        assert len(items) == 2

        # Verify field mapping for first item
        burguer = items[0]
        assert burguer["id"] == "cat-uuid-001"
        assert burguer["name"] == "X-Burguer"
        assert burguer["description"] == "Artesanal 180g"
        assert burguer["price"] == 25.00          # price_cents / 100
        assert burguer["price_cents"] == 2500
        assert burguer["stock_status"] == "in"
        assert burguer["metadata"] == {"calories": 450}

        # None description and metadata must be coerced to "" and {}
        cola = items[1]
        assert cola["description"] == ""
        assert cola["metadata"] == {}

    @pytest.mark.asyncio
    async def test_empty_catalog_returns_string_message(self):
        """DB returns no rows → returns the 'no products' string, not a dict."""
        db = MockDB(responses={"catalog": []})
        result = await execute_get_catalog("tenant-uuid-002", db)

        assert isinstance(result, str)
        assert "No active products" in result

    @pytest.mark.asyncio
    async def test_db_exception_returns_error_string(self):
        """Exception inside the DB call → returns the Portuguese apology string."""
        db = MockDB(responses={"catalog": ConnectionError("timeout")})
        result = await execute_get_catalog("tenant-uuid-003", db)

        assert isinstance(result, str)
        assert "catálogo" in result.lower()

    @pytest.mark.asyncio
    async def test_success_populates_in_memory_cache(self):
        """After a successful call, tenant_id must be a key in _catalog_cache."""
        tenant_id = "tenant-cache-test"
        _catalog_cache.pop(tenant_id, None)          # ensure clean state

        db = MockDB(responses={"catalog": _CATALOG_ROWS})
        await execute_get_catalog(tenant_id, db)

        assert tenant_id in _catalog_cache
        assert len(_catalog_cache[tenant_id]) == 2


# ─────────────────────────────────────────────────────────────────────────────
# execute_check_availability
# ─────────────────────────────────────────────────────────────────────────────

# 2027-03-01 = Monday (weekday 0).  Slots with 60-min duration: 09:00, 10:00, 11:00.
_MONDAY_2027 = "2027-03-01"
# 2027-03-02 = Tuesday — no hours configured in _TENANT_AGENDA → business closed.
_TUESDAY_2027 = "2027-03-02"


class TestCheckAvailability:

    @pytest.mark.asyncio
    async def test_invalid_date_format_returns_error(self):
        """Non-ISO string hits the ValueError branch before any DB call."""
        db = MockDB()
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": "nao-e-uma-data"}, db
        )

        assert "error" in result
        assert "inválid" in result["error"].lower()
        assert "YYYY-MM-DD" in result["error"]

    @pytest.mark.asyncio
    async def test_past_date_returns_error(self):
        """2020-01-01 is in the past → rejected before any DB call."""
        db = MockDB()
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": "2020-01-01"}, db
        )

        assert "error" in result
        assert "passado" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_tenant_not_found_returns_error(self):
        """Tenant lookup returns None → 'Configurações do negócio' error."""
        db = MockDB(responses={"tenants": None})
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _MONDAY_2027}, db
        )

        assert "error" in result
        assert "negócio" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_invalid_slot_duration_returns_error(self):
        """slot_duration_min = 0 is rejected by the new validation guard."""
        tenant_data = {
            "business_info": {
                "slot_duration_min": 0,
                "hours": {"monday": {"open": "09:00", "close": "12:00"}},
            }
        }
        db = MockDB(responses={"tenants": tenant_data, "appointments": []})
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _MONDAY_2027}, db
        )

        assert "error" in result
        assert "slot" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_business_closed_on_day_with_no_hours(self):
        """Tuesday (2027-03-02) has no configured hours → closed response."""
        db = MockDB(responses={"tenants": _TENANT_AGENDA, "appointments": []})
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _TUESDAY_2027}, db
        )

        assert result["available_slots"] == []
        assert "fechado" in result.get("message", "").lower()

    @pytest.mark.asyncio
    async def test_no_bookings_returns_all_slots(self):
        """With zero existing appointments every generated slot is available."""
        db = MockDB(responses={"tenants": _TENANT_AGENDA, "appointments": []})
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _MONDAY_2027}, db
        )

        assert "error" not in result
        assert result["date"] == _MONDAY_2027
        assert result["slot_duration_min"] == 60
        # 09:00 open, 12:00 close, 60-min slots → exactly three slots
        assert result["available_slots"] == ["09:00", "10:00", "11:00"]

    @pytest.mark.asyncio
    async def test_booked_slot_is_removed_from_available(self):
        """09:00 is booked → only 10:00 and 11:00 remain available."""
        db = MockDB(
            responses={
                "tenants": _TENANT_AGENDA,
                "appointments": [_BOOKED_09],
            }
        )
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _MONDAY_2027}, db
        )

        assert "error" not in result
        assert "09:00" not in result["available_slots"]
        assert "10:00" in result["available_slots"]
        assert "11:00" in result["available_slots"]

    @pytest.mark.asyncio
    async def test_all_slots_booked_returns_empty_list(self):
        """All three slots booked → available_slots is empty (not absent)."""
        all_booked = [
            {"scheduled_at": "2027-03-01T09:00:00+00:00", "duration_min": 60},
            {"scheduled_at": "2027-03-01T10:00:00+00:00", "duration_min": 60},
            {"scheduled_at": "2027-03-01T11:00:00+00:00", "duration_min": 60},
        ]
        db = MockDB(
            responses={"tenants": _TENANT_AGENDA, "appointments": all_booked}
        )
        result = await execute_check_availability(
            "tenant-uuid-001", {"date": _MONDAY_2027}, db
        )

        assert "error" not in result
        assert result["available_slots"] == []


# ─────────────────────────────────────────────────────────────────────────────
# execute_book_appointment
# ─────────────────────────────────────────────────────────────────────────────

class TestBookAppointment:
    """
    execute_book_appointment calls execute_check_availability internally,
    so the same MockDB instance must serve both the tenant lookup for
    availability AND the appointment insert that follows.
    """

    @pytest.mark.asyncio
    async def test_success_returns_appointment_id(self):
        """
        Happy path: slot 09:00 is free (no bookings), insert succeeds.
        Return value must include appointment_id and success=True.
        """
        db = MockDB(
            responses={
                "tenants": _TENANT_AGENDA,
                "appointments": [],          # no existing bookings
            },
            insert_responses={
                "appointments": [{"id": "appt-uuid-new-001"}],
                "notifications": [],
            },
        )
        params = {
            "date": _MONDAY_2027,
            "time": "09:00",
            "customer_name": "Maria Souza",
            "customer_phone": "+5521988880000",
        }
        result = await execute_book_appointment("tenant-uuid-001", params, db)

        assert "error" not in result
        assert result["success"] is True
        assert result["appointment_id"] == "appt-uuid-new-001"
        assert _MONDAY_2027 in result["scheduled_at"]

    @pytest.mark.asyncio
    async def test_slot_no_longer_available_returns_error(self):
        """
        09:00 is booked → check_availability drops it → booking 09:00 fails
        with 'não está mais disponível'.
        """
        db = MockDB(
            responses={
                "tenants": _TENANT_AGENDA,
                "appointments": [_BOOKED_09],   # 09:00 already taken
            },
            insert_responses={"appointments": [{"id": "appt-uuid-new-001"}]},
        )
        params = {
            "date": _MONDAY_2027,
            "time": "09:00",
            "customer_name": "Carlos Lima",
            "customer_phone": "+5531977770000",
        }
        result = await execute_book_appointment("tenant-uuid-001", params, db)

        assert "error" in result
        assert "disponível" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_check_availability_error_propagates(self):
        """
        When the internal check_availability returns an error (e.g. tenant
        not found), book_appointment must propagate it unchanged.
        """
        db = MockDB(responses={"tenants": None})   # tenant not found
        params = {
            "date": _MONDAY_2027,
            "time": "09:00",
            "customer_name": "Ana Lima",
            "customer_phone": "+5541966660000",
        }
        result = await execute_book_appointment("tenant-uuid-001", params, db)

        assert "error" in result
        assert "negócio" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_insert_failure_returns_error(self):
        """
        Availability check passes but appointments.insert returns [] (empty)
        → 'Falha ao registrar agendamento'.
        """
        db = MockDB(
            responses={
                "tenants": _TENANT_AGENDA,
                "appointments": [],
            },
            insert_responses={
                "appointments": [],          # empty → appt_resp.data is falsy
                "notifications": [],
            },
        )
        params = {
            "date": _MONDAY_2027,
            "time": "09:00",
            "customer_name": "Pedro Rocha",
            "customer_phone": "+5551955550000",
        }
        result = await execute_book_appointment("tenant-uuid-001", params, db)

        assert "error" in result
        assert "agendamento" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_optional_catalog_id_is_accepted(self):
        """catalog_id is an optional field; providing it must not cause failures."""
        db = MockDB(
            responses={
                "tenants": _TENANT_AGENDA,
                "appointments": [],
            },
            insert_responses={
                "appointments": [{"id": "appt-uuid-svc-001"}],
                "notifications": [],
            },
        )
        params = {
            "date": _MONDAY_2027,
            "time": "10:00",
            "customer_name": "Fernanda Costa",
            "customer_phone": "+5561944440000",
            "catalog_id": "cat-uuid-001",
            "notes": "Corte degradê",
        }
        result = await execute_book_appointment("tenant-uuid-001", params, db)

        assert "error" not in result
        assert result["appointment_id"] == "appt-uuid-svc-001"


# ─────────────────────────────────────────────────────────────────────────────
# execute_generate_checkout
# ─────────────────────────────────────────────────────────────────────────────

# Mercado Pago mock helpers — reused across tests
def _make_mp_mock(status: int = 201, init_point: str = "https://mp.com/pay/abc", pref_id: str = "pref-abc-123"):
    """Build a sys.modules-compatible mercadopago mock."""
    mock_sdk_instance = MagicMock()
    mock_sdk_instance.preference.return_value.create.return_value = {
        "status": status,
        "response": {"init_point": init_point, "id": pref_id},
    }
    mock_mp_module = MagicMock()
    mock_mp_module.SDK.return_value = mock_sdk_instance
    return mock_mp_module


class TestGenerateCheckout:

    @pytest.mark.asyncio
    async def test_success_returns_checkout_url_and_updates_order(self):
        """
        Happy path: order found, tenant has MP token, preference created (201).
        Result must include checkout_url, payment_ref, success=True and total.
        The orders.update() and notifications.insert() chains must not crash.
        """
        db = MockDB(
            responses={"orders": _MOCK_ORDER, "tenants": _MOCK_TENANT_PAYMENT},
            insert_responses={"notifications": []},
        )
        mock_mp = _make_mp_mock(status=201, init_point="https://mp.com/pay/abc", pref_id="pref-abc-123")

        with patch.dict(sys.modules, {"mercadopago": mock_mp}):
            result = await execute_generate_checkout(
                "tenant-uuid-001", {"order_id": "order-uuid-001"}, db
            )

        assert "error" not in result
        assert result["success"] is True
        assert result["checkout_url"] == "https://mp.com/pay/abc"
        assert result["payment_ref"] == "pref-abc-123"
        assert result["order_id"] == "order-uuid-001"
        assert result["total"] == 50.00     # 5000 cents / 100

    @pytest.mark.asyncio
    async def test_order_not_found_returns_error(self):
        """orders.maybe_single() returns None → order not found error."""
        db = MockDB(responses={"orders": None, "tenants": _MOCK_TENANT_PAYMENT})
        result = await execute_generate_checkout(
            "tenant-uuid-001", {"order_id": "order-uuid-MISSING"}, db
        )

        assert "error" in result
        assert "pedido" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_tenant_not_found_returns_error(self):
        """tenants.maybe_single() returns None → payment config not found error."""
        db = MockDB(responses={"orders": _MOCK_ORDER, "tenants": None})
        result = await execute_generate_checkout(
            "tenant-uuid-001", {"order_id": "order-uuid-001"}, db
        )

        assert "error" in result
        assert "pagamento" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_missing_mp_token_returns_error(self):
        """payment_config exists but mp_access_token is absent → error."""
        tenant_no_token = {"payment_config": {}, "display_name": "Loja Sem Token"}
        db = MockDB(responses={"orders": _MOCK_ORDER, "tenants": tenant_no_token})
        result = await execute_generate_checkout(
            "tenant-uuid-001", {"order_id": "order-uuid-001"}, db
        )

        assert "error" in result
        assert "configurado" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_mercadopago_api_error_returns_error(self):
        """MP returns status 500 → 'Falha ao gerar link de pagamento'."""
        db = MockDB(
            responses={"orders": _MOCK_ORDER, "tenants": _MOCK_TENANT_PAYMENT},
            insert_responses={"notifications": []},
        )
        mock_mp = _make_mp_mock(status=500)

        with patch.dict(sys.modules, {"mercadopago": mock_mp}):
            result = await execute_generate_checkout(
                "tenant-uuid-001", {"order_id": "order-uuid-001"}, db
            )

        assert "error" in result
        assert "pagamento" in result["error"].lower()


# ─────────────────────────────────────────────────────────────────────────────
# execute_calculate_shipping
# ─────────────────────────────────────────────────────────────────────────────

class TestCalculateShipping:
    """
    Shipping rule in _TENANT_SHIPPING:
      zip_prefix='01', cost_cents=1500, free_above_cents=10000
    """

    @pytest.mark.asyncio
    async def test_standard_cost_applied_below_free_threshold(self):
        """
        ZIP '01310100' matches prefix '01'.
        Total 5000 cents (R$50) < free_above_cents 10000 → cost = R$15.
        """
        db = MockDB(responses={"tenants": _TENANT_SHIPPING})
        result = await execute_calculate_shipping(
            "tenant-uuid-001",
            {"zip_code": "01310100", "items_total_cents": 5000},
            db,
        )

        assert "error" not in result
        assert result["zip_code"] == "01310100"
        assert result["shipping_cost_cents"] == 1500
        assert result["shipping_cost"] == 15.00
        assert result["free_shipping"] is False

    @pytest.mark.asyncio
    async def test_free_shipping_at_or_above_threshold(self):
        """
        ZIP '01310100', total 12000 cents (R$120) ≥ free_above_cents 10000
        → cost = 0, free_shipping = True.
        """
        db = MockDB(responses={"tenants": _TENANT_SHIPPING})
        result = await execute_calculate_shipping(
            "tenant-uuid-001",
            {"zip_code": "01310100", "items_total_cents": 12000},
            db,
        )

        assert result["shipping_cost_cents"] == 0
        assert result["shipping_cost"] == 0.00
        assert result["free_shipping"] is True

    @pytest.mark.asyncio
    async def test_unmatched_zip_prefix_returns_zero_cost(self):
        """
        ZIP '99999999' has no matching rule → cost = 0 (default),
        free_shipping = True (0 == 0).
        """
        db = MockDB(responses={"tenants": _TENANT_SHIPPING})
        result = await execute_calculate_shipping(
            "tenant-uuid-001",
            {"zip_code": "99999999", "items_total_cents": 5000},
            db,
        )

        assert result["shipping_cost_cents"] == 0
        assert result["free_shipping"] is True

    @pytest.mark.asyncio
    async def test_tenant_not_found_returns_error(self):
        """tenants.maybe_single() returns None → 'frete não encontradas' error."""
        db = MockDB(responses={"tenants": None})
        result = await execute_calculate_shipping(
            "tenant-uuid-001",
            {"zip_code": "01310100", "items_total_cents": 5000},
            db,
        )

        assert "error" in result
        assert "frete" in result["error"].lower()


# ─────────────────────────────────────────────────────────────────────────────
# execute_human_handoff
# ─────────────────────────────────────────────────────────────────────────────

class TestHumanHandoff:

    @pytest.mark.asyncio
    async def test_success_returns_correct_dict(self):
        """
        Happy path: conversations.update() and notifications.insert() both
        succeed silently.  Return value must be success=True with a message.
        """
        db = MockDB()    # no responses needed — callers don't inspect results
        result = await execute_human_handoff(
            tenant_id="tenant-uuid-001",
            params={"reason": "Cliente pediu falar com humano"},
            db=db,
            conversation_id="conv-uuid-001",
        )

        assert result["success"] is True
        assert "atendente" in result["message"].lower()

    @pytest.mark.asyncio
    async def test_reason_param_accepted_without_error(self):
        """
        Verify that a longer, realistic reason string is handled without errors.
        Guards against accidental length truncation or serialisation issues.
        """
        db = MockDB()
        long_reason = (
            "Cliente relatou problema grave com o pedido #12345 e ameaçou "
            "registrar reclamação no Procon. Necessita de atendimento imediato."
        )
        result = await execute_human_handoff(
            tenant_id="tenant-uuid-001",
            params={"reason": long_reason},
            db=db,
            conversation_id="conv-uuid-002",
        )

        assert "error" not in result
        assert result["success"] is True
