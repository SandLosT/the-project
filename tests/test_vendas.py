import pytest
from tools import execute_calculate_order

class MockDB:
    def __init__(self):
        self.current_table = None
        self.data = {
            "catalog": [
                {"id": "prod1", "name": "Produto 1", "price_cents": 1000, "stock_status": "in", "is_active": True, "tenant_id": "tenant1"},
                {"id": "prod2", "name": "Produto 2", "price_cents": 2000, "stock_status": "in", "is_active": True, "tenant_id": "tenant1"},
                {"id": "prod3", "name": "Produto 3", "price_cents": 1500, "stock_status": "out", "is_active": True, "tenant_id": "tenant1"},
            ],
            "tenants": [
                {"id": "tenant1", "business_info": {"shipping_rules": [{"zip_prefix": "123", "cost_cents": 500}]}}
            ]
        }

    def table(self, name):
        self.current_table = name
        return self

    def select(self, *args):
        return self

    def eq(self, column, value):
        self.data[self.current_table] = [row for row in self.data[self.current_table] if row[column] == value]
        return self

    def in_(self, column, values):
        self.data[self.current_table] = [row for row in self.data[self.current_table] if row[column] in values]
        return self

    def maybe_single(self):
        self.data[self.current_table] = self.data[self.current_table][:1]
        return self

    def insert(self, data):
        self.data[self.current_table].append(data)
        return self
        class Response:
            data = self.data[self.current_table]
        return Response()

@pytest.mark.asyncio
async def test_calculate_order_happy_path():
    db = MockDB()
    params = {
        "items": [{"item_id": "prod1", "quantity": 2}, {"item_id": "prod2", "quantity": 1}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert result["subtotal"] == 40.00
    assert result["total"] == 45.00  # Inclui frete

@pytest.mark.asyncio
async def test_calculate_order_nonexistent_product():
    db = MockDB()
    params = {
        "items": [{"item_id": "prodX", "quantity": 1}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert "error" in result
    assert "não encontrado" in result["error"]

@pytest.mark.asyncio
async def test_calculate_order_insufficient_stock():
    db = MockDB()
    params = {
        "items": [{"item_id": "prod1", "quantity": 10}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert "error" in result
    assert "fora de estoque" in result["error"]

@pytest.mark.asyncio
async def test_calculate_order_invalid_quantity():
    db = MockDB()
    params = {
        "items": [{"item_id": "prod1", "quantity": -1}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert "error" in result
    assert "quantidade inválida" in result["error"]

@pytest.mark.asyncio
async def test_calculate_order_shipping_calculation():
    db = MockDB()
    params = {
        "items": [{"item_id": "prod1", "quantity": 1}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000",
        "zip_code": "12345"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert result["shipping"] == 5.00
    assert result["total"] == 15.00

@pytest.mark.asyncio
async def test_calculate_order_type_error():
    db = MockDB()
    params = {
        "items": [{"item_id": "prod1", "quantity": "duas"}],
        "customer_name": "Cliente Teste",
        "customer_phone": "+5511999990000"
    }
    result = await execute_calculate_order("tenant1", params, db, {"enable_shipping": True})
    assert "error" in result
    assert "quantidade inválida" in result["error"]
