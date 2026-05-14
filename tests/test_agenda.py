import pytest
from tools import execute_check_availability

@pytest.mark.asyncio
async def test_execute_check_availability():
    # Mock database and parameters
    class MockDB:
        def table(self, name):
            return self

        def select(self, *args):
            return self

        def eq(self, *args):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            return MockResponse()

        def gte(self, *args):
            return self

        def lt(self, *args):
            return self

        def in_(self, *args):
            return self

    class MockResponse:
        data = {
            "business_info": {
                "slot_duration_min": 30,
                "hours": {
                    "monday": {"open": "09:00", "close": "17:00"},
                },
            }
        }

    tenant_id = "test_tenant"
    params = {"date": "2023-10-09"}  # A Monday
    db = MockDB()

    result = await execute_check_availability(tenant_id, params, db)
    assert "available_slots" in result
    assert result["slot_duration_min"] == 30
