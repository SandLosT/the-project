import pytest
from tools import execute_check_availability

@pytest.mark.asyncio
async def test_execute_check_availability():
    # Mock database and parameters
    class MockDB:
        def __init__(self, data=None):
            self.data = data or {}
            self.current_table = None
    def table(self, name):
        self.current_table = name
        return self
    def select(self, *args): return self
    def eq(self, *args): return self
    def in_(self, column, values):
        if self.current_table in self.data:
            self.data[self.current_table] = [r for r in self.data[self.current_table] if r.get(column) in values]
        return self
    def maybe_single(self): return self
    def insert(self, payload): 
        self.inserted_data = payload
        return self
    def execute(self):
        # Se for insert, retorna o que foi inserido. Se for select, retorna a tabela.
        res = self.data.get(self.current_table, [])
        if hasattr(self, 'inserted_data') and self.current_table == 'orders':
            res = self.inserted_data
        class resp: data = res
        return resp

        def gte(self, *args):
            return self

        def lt(self, *args):
            return self

        def in_(self, *args):
            return self

        def gte(self, *args):
            return self

        def lt(self, *args):
            return self

        def in_(self, *args):
            return self

    class MockResponseTenants:
        data = {
            "business_info": {
                "slot_duration_min": 30,
                "hours": {
                    "monday": {"open": "09:00", "close": "17:00"},
                },
            }
        }

    class MockResponseAppointments:
        data = []  # Lista vazia para simular nenhum agendamento

    class MockResponseDefault:
        data = None
    tenant_id = "test_tenant"  # Definindo tenant_id
    params = {"date": "2023-10-09"}  # A Monday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "available_slots" in result
    assert result["slot_duration_min"] == 30
import pytest
from tools import execute_check_availability

@pytest.mark.asyncio
async def test_conflict_schedule():
    class MockDB:
            def __init__(self):
                self.current_table = None

            def table(self, name):
                self.current_table = name
                return self

            def select(self, *args):
                return self

            def eq(self, *args):
                return self

            def maybe_single(self):
                return self

            def gte(self, *args):
                return self

            def lt(self, *args):
                return self

            def in_(self, *args):
                return self

            def execute(self):
                if self.current_table == "tenants":
                    return MockResponseTenants()
                elif self.current_table == "appointments":
                    return MockResponseAppointmentsConflict()
                return MockResponseDefault()

    class MockResponseTenants:
        data = {
            "business_info": {
                "slot_duration_min": 30,
                "hours": {
                    "monday": {"open": "09:00", "close": "17:00"},
                },
            }
        }

    class MockResponseAppointmentsConflict:
        data = [
            {"scheduled_at": "2023-10-09T10:00:00Z", "status": "confirmed"},
            {"scheduled_at": "2023-10-09T10:30:00Z", "status": "confirmed"},
            {"scheduled_at": "2023-10-09T11:00:00Z", "status": "pending"},
        ]

    class MockResponseDefault:
        data = None

    tenant_id = "test_tenant"
    params = {"date": "2023-10-09"}  # A Monday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "10:00" not in result["available_slots"]
    assert "10:30" not in result["available_slots"]
    assert "11:00" not in result["available_slots"]

@pytest.mark.asyncio
async def test_invalid_date_format():
    class MockDB:
            def __init__(self):
                self.current_table = None

            def table(self, name):
                self.current_table = name
                return self

            def select(self, *args):
                return self

            def eq(self, *args):
                return self

            def maybe_single(self):
                return self

            def execute(self):
                return MockResponseDefault()

            def gte(self, *args):
                return self

            def lt(self, *args):
                return self

            def in_(self, *args):
                return self

    class MockResponseDefault:
        data = None

    tenant_id = "test_tenant"
    params = {"date": "2026-02-31"}  # Invalid date
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert result == {"error": "Data no passado não é permitida."}

@pytest.mark.asyncio
async def test_past_date():
    class MockDB:
        def __init__(self):
            self.current_table = None

        def table(self, name):
            self.current_table = name
            return self

        def select(self, *args):
            return self

        def eq(self, *args):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            return MockResponseDefault()

        def gte(self, *args):
            return self

        def lt(self, *args):
            return self

        def in_(self, *args):
            return self

    class MockResponseDefault:
        data = None

    tenant_id = "test_tenant"
    params = {"date": "2020-01-01"}  # Past date
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "error" in result

@pytest.mark.asyncio
async def test_business_closed():
    class MockDB:
        def __init__(self):
            self.current_table = None

        def table(self, name):
            self.current_table = name
            return self

        def select(self, *args):
            return self

        def eq(self, *args):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            if self.current_table == "tenants":
                return MockResponseTenants()
            return MockResponseDefault()

    class MockResponseTenants:
        data = {
            "business_info": {
                "slot_duration_min": 30,
                "hours": {
                    "monday": {"open": "09:00", "close": "17:00"},
                },
            }
        }

    class MockResponseDefault:
        data = None

    tenant_id = "test_tenant"
    params = {"date": "2023-10-08"}  # A Sunday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert result["available_slots"] == []

@pytest.mark.asyncio
async def test_edge_cases():
    class MockDB:
        def __init__(self):
            self.current_table = None

        def table(self, name):
            self.current_table = name
            return self

        def select(self, *args):
            return self

        def eq(self, *args):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            if self.current_table == "tenants":
                return MockResponseTenantsEdge()
            return MockResponseDefault()

    class MockResponseTenantsEdge:
        data = {
            "business_info": {
                "slot_duration_min": 0,  # Edge case for slot duration
                "hours": {
                    "monday": {"open": "17:00", "close": "09:00"},  # Edge case for hours
                },
            }
        }

    class MockResponseDefault:
        data = None

    tenant_id = "test_tenant"
    params = {"date": "2023-10-09"}  # A Monday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "error" in result

@pytest.mark.asyncio
async def test_nonexistent_tenant():
    class MockDB:
            def __init__(self):
                self.current_table = None

            def table(self, name):
                self.current_table = name
                return self

            def select(self, *args):
                return self

            def eq(self, *args):
                return self

            def maybe_single(self):
                return self

            def execute(self):
                return MockResponseNonexistentTenant()

    class MockResponseNonexistentTenant:
        data = None  # Simulate nonexistent tenant

    tenant_id = "nonexistent_tenant"
    params = {"date": "2023-10-09"}  # A Monday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "error" in result
