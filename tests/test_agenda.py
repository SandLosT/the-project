import pytest
from tools import execute_check_availability

@pytest.mark.asyncio
async def test_execute_check_availability():
    # Mock database and parameters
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
            elif self.current_table == "appointments":
                return MockResponseAppointments()
            return MockResponseDefault()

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
