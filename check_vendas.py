import asyncio
from datetime import datetime

# Simulando a função do tools.py para teste isolado
async def teste_direto_vendas():
    print("🚀 Iniciando Teste Direto de Vendas...")
    
    # Simulação dos dados que viriam do Supabase
    catalog = {
        "prod1": {"id": "prod1", "name": "Café", "price_cents": 1500, "is_active": True, "stock_status": "in"},
        "prod2": {"id": "prod2", "name": "Açúcar", "price_cents": 500, "is_active": True, "stock_status": "in"}
    }
    
    # Parâmetros que a IA enviaria
    params = {
        "items": [{"item_id": "prod1", "quantity": 2}, {"item_id": "prod2", "quantity": 1}],
        "customer_name": "Jhon",
        "customer_phone": "123456789"
    }

    # Lógica de Cálculo
    subtotal = 0
    items_resolved = []
    
    for item_in in params["items"]:
        prod = catalog.get(item_in["item_id"])
        if prod:
            line_total = prod["price_cents"] * item_in["quantity"]
            subtotal += line_total
            items_resolved.append({
                "name": prod["name"],
                "qty": item_in["quantity"],
                "total": line_total
            })

    print(f"✅ Itens Processados: {items_resolved}")
    print(f"💰 Subtotal: R${subtotal/100:.2f}")
    
    if subtotal == 3500: # 2x1500 + 1x500
        print("⭐ SUCESSO: O cálculo está correto!")
    else:
        print("❌ ERRO: O cálculo divergiu.")

if __name__ == "__main__":
    asyncio.run(teste_direto_vendas())