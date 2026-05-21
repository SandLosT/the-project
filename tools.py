"""
Guardian tool catalog — JSON schemas for OpenAI function calling + Python executors.

Design contract:
  - Schemas are what the AI sees. `tenant_id` never appears in schemas.
  - Executors receive `tenant_id` injected by the backend and always query the DB
    for authoritative data (prices, availability). The AI cannot supply these values.
"""
from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

from cachetools import TTLCache

log = logging.getLogger("guardian.tools")

# In-memory catalog cache: per-tenant, 60-second TTL
_catalog_cache: TTLCache = TTLCache(maxsize=200, ttl=60)

# ─────────────────────────────────────────────────────────────
# OpenAI tool schemas
# ─────────────────────────────────────────────────────────────

TOOL_GET_CATALOG: dict = {
    "type": "function",
    "function": {
        "name": "get_catalog",
        "description": (
            "Retorna os itens ativos do catálogo do negócio (produtos ou serviços) "
            "com nome, preço e disponibilidade. Use antes de responder perguntas sobre produtos."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

TOOL_CALCULATE_ORDER: dict = {
    "type": "function",
    "function": {
        "name": "calculate_order",
        "description": (
            "Valida os itens e calcula o total do pedido usando preços autoritativos do banco. "
            "Cria o registro de pedido e retorna o order_id necessário para generate_checkout. "
            "Para itens vendidos por peso (sale_unit='kg' ou 'g'), informe quantity como o valor "
            "numérico e unit como a unidade (ex: quantity=300, unit='g' para 300 gramas)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "description": "Itens do pedido.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "item_id": {
                                "type": "string",
                                "description": "UUID do item no catálogo (use get_catalog para obtê-lo).",
                            },
                            "quantity": {
                                "type": "number",
                                "description": (
                                    "Quantidade desejada. Para itens por unidade: número inteiro. "
                                    "Para itens por peso: valor numérico no unit informado "
                                    "(ex: 300 para 300 g, 2.5 para 2,5 kg)."
                                ),
                                "minimum": 0,
                            },
                            "unit": {
                                "type": "string",
                                "enum": ["unit", "kg", "g"],
                                "description": (
                                    "Unidade de medida: 'unit' para itens por peça (padrão), "
                                    "'kg' ou 'g' para itens vendidos por peso."
                                ),
                            },
                        },
                        "required": ["item_id", "quantity"],
                    },
                },
                "customer_name": {"type": "string", "description": "Nome completo do cliente."},
                "customer_phone": {
                    "type": "string",
                    "description": "Telefone do cliente no formato E.164 (ex: +5511999990000).",
                },
                "zip_code": {
                    "type": "string",
                    "description": "CEP do destinatário — informe apenas se o cliente quiser entrega.",
                },
            },
            "required": ["items", "customer_name", "customer_phone"],
        },
    },
}

TOOL_CHECK_AVAILABILITY: dict = {
    "type": "function",
    "function": {
        "name": "check_availability",
        "description": "Retorna os horários livres para agendamento na data informada.",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Data desejada no formato YYYY-MM-DD.",
                },
            },
            "required": ["date"],
        },
    },
}

TOOL_BOOK_APPOINTMENT: dict = {
    "type": "function",
    "function": {
        "name": "book_appointment",
        "description": (
            "Confirma um agendamento para o cliente. "
            "Sempre chame check_availability antes para garantir que o horário está livre."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Data no formato YYYY-MM-DD."},
                "time": {"type": "string", "description": "Horário no formato HH:MM."},
                "customer_name": {"type": "string", "description": "Nome completo do cliente."},
                "customer_phone": {"type": "string", "description": "Telefone do cliente."},
                "notes": {"type": "string", "description": "Observações adicionais (opcional)."},
                "catalog_id": {
                    "type": "string",
                    "description": "UUID do serviço a ser agendado (opcional, use get_catalog para obter).",
                },
            },
            "required": ["date", "time", "customer_name", "customer_phone"],
        },
    },
}

TOOL_GENERATE_CHECKOUT: dict = {
    "type": "function",
    "function": {
        "name": "generate_checkout",
        "description": (
            "Gera o link de pagamento PIX/cartão via Mercado Pago para um pedido existente. "
            "Só chame após calculate_order retornar um order_id."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "UUID do pedido retornado por calculate_order.",
                },
            },
            "required": ["order_id"],
        },
    },
}

TOOL_CALCULATE_SHIPPING: dict = {
    "type": "function",
    "function": {
        "name": "calculate_shipping",
        "description": "Calcula o custo de frete para um CEP com base nas regras do negócio.",
        "parameters": {
            "type": "object",
            "properties": {
                "zip_code": {"type": "string", "description": "CEP do destinatário (somente números)."},
                "items_total_cents": {
                    "type": "integer",
                    "description": "Valor total dos itens em centavos (para calcular frete grátis).",
                },
            },
            "required": ["zip_code", "items_total_cents"],
        },
    },
}

TOOL_HUMAN_HANDOFF: dict = {
    "type": "function",
    "function": {
        "name": "human_handoff",
        "description": (
            "Solicita atendimento humano e notifica o dono do negócio imediatamente. "
            "Use quando a IA não consegue resolver, o cliente pedir explicitamente, "
            "ou houver reclamações graves."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "description": "Motivo pelo qual o atendimento humano é necessário.",
                },
            },
            "required": ["reason"],
        },
    },
}


def build_tools(feature_flags: dict) -> list[dict]:
    """
    Return only the tools relevant to this tenant's enabled features.
    Tools not in this list are invisible to the AI, preventing hallucination.
    """
    tools = [TOOL_GET_CATALOG]

    if feature_flags.get("enable_appointments"):
        tools.append(TOOL_CHECK_AVAILABILITY)
        tools.append(TOOL_BOOK_APPOINTMENT)

    if feature_flags.get("enable_payments"):
        tools.append(TOOL_CALCULATE_ORDER)
        tools.append(TOOL_GENERATE_CHECKOUT)

    if feature_flags.get("enable_shipping"):
        tools.append(TOOL_CALCULATE_SHIPPING)

    tools.append(TOOL_HUMAN_HANDOFF)  # always available
    return tools


# ─────────────────────────────────────────────────────────────
# Tool executors — tenant_id is always injected here, never from the AI
# ─────────────────────────────────────────────────────────────

async def execute_get_catalog(tenant_id: str, db) -> dict:
    tenant_id = str(tenant_id)

    try:
        response = (
            db.table("catalog")
            .select("*")
            .eq("tenant_id", tenant_id)
            .eq("is_active", True)   # boolean filter
            .execute()
        )
    except Exception as exc:
        log.error(json.dumps({"event": "get_catalog_error", "tenant_id": tenant_id, "error": str(exc)}))
        return "Desculpe, não consegui acessar o catálogo no momento. Tente novamente em instantes."

    rows = response.data or []

    if not rows:
        return "No active products found in the database for this store."

    items = []
    for row in rows:
        sale_unit = row.get("sale_unit", "unit")
        price_label = (
            f"R$ {row['price_cents']/100:,.2f}/kg".replace(",", "X").replace(".", ",").replace("X", ".")
            if sale_unit in ("kg", "g")
            else f"R$ {row['price_cents']/100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        )
        item: dict = {
            "id": row["id"],
            "name": row["name"],
            "description": row.get("description") or "",
            "type": row["type"],
            "sale_unit": sale_unit,
            "price_cents": row["price_cents"],
            "price_display": price_label,
            "stock_status": row["stock_status"],
        }
        if sale_unit in ("kg", "g"):
            item["min_fraction_grams"] = row.get("min_fraction_grams")
        items.append(item)

    _catalog_cache[tenant_id] = items
    return {"items": items}


def _apply_shipping_rules(zip_code: str, subtotal_cents: int, business_info: dict) -> int:
    """Resolve frete aplicando as regras do negócio em ordem."""
    for rule in business_info.get("shipping_rules", []):
        prefix = rule.get("zip_prefix", "")
        if not zip_code.startswith(prefix):
            continue
        free_above = rule.get("free_above_cents", 0)
        if free_above and subtotal_cents >= free_above:
            return 0
        return int(rule.get("cost_cents", 0))
    return 0


async def execute_calculate_order(
    tenant_id: str, params: dict, db, feature_flags: dict, conversation_id: str | None = None
) -> dict:
    from services.weighing import normalize_to_grams, snap_to_fraction, weighable_line_cents

    items_input: list[dict] = params["items"]
    customer_name: str = params["customer_name"]
    customer_phone: str = params["customer_phone"]
    zip_code: str | None = params.get("zip_code")

    item_ids = [i["item_id"] for i in items_input]

    # Prices and units come from DB — the AI cannot supply or override them
    resp = (
        db.table("catalog")
        .select("id, name, price_cents, stock_status, is_active, sale_unit, min_fraction_grams")
        .eq("tenant_id", tenant_id)
        .in_("id", item_ids)
        .execute()
    )
    catalog_map: dict[str, Any] = {row["id"]: row for row in (resp.data or [])}

    if not resp.data:
        return {"error": "Nenhum produto encontrado no catálogo para os itens solicitados."}

    items_resolved = []
    subtotal_cents = 0

    for item_input in items_input:
        item_id = item_input["item_id"]
        raw_qty = item_input.get("quantity")
        request_unit: str = item_input.get("unit", "unit")

        if item_id not in catalog_map:
            return {"error": f"Item '{item_id}' não encontrado no catálogo deste negócio."}

        cat = catalog_map[item_id]
        if not cat["is_active"]:
            return {"error": f"Item '{cat['name']}' não está disponível no momento."}
        if cat["stock_status"] == "out":
            return {"error": f"Item '{cat['name']}' está fora de estoque."}

        sale_unit: str = cat.get("sale_unit") or "unit"

        if sale_unit in ("kg", "g"):
            # Weighable path — authoritative math from weighing service
            try:
                raw_qty_float = float(raw_qty)
            except (ValueError, TypeError):
                return {"error": f"Quantidade inválida para '{cat['name']}'. Informe um número."}

            # If the AI sent unit='unit' for a weighable item, treat quantity as grams
            effective_unit = request_unit if request_unit in ("kg", "g") else "g"
            try:
                grams = normalize_to_grams(raw_qty_float, effective_unit)
            except ValueError as exc:
                return {"error": str(exc)}

            min_frac: int = cat.get("min_fraction_grams") or 1
            try:
                grams = snap_to_fraction(grams, min_frac)
            except ValueError as exc:
                return {"error": f"{cat['name']}: {exc}"}

            line_total = weighable_line_cents(grams, cat["price_cents"])
            subtotal_cents += line_total
            items_resolved.append({
                "catalog_id": item_id,
                "name": cat["name"],
                "sale_unit": sale_unit,
                "grams": grams,
                "price_per_kg_cents": cat["price_cents"],
                "line_total_cents": line_total,
            })

        else:
            # Unit path — unchanged integer arithmetic
            try:
                qty = int(raw_qty)
            except (ValueError, TypeError):
                return {"error": f"Quantidade inválida para o item '{item_id}'. Deve ser um número inteiro."}

            line_total = cat["price_cents"] * qty
            subtotal_cents += line_total
            items_resolved.append({
                "catalog_id": item_id,
                "name": cat["name"],
                "sale_unit": "unit",
                "qty": qty,
                "unit_price_cents": cat["price_cents"],
                "line_total_cents": line_total,
            })

    shipping_cents = 0
    if zip_code and feature_flags.get("enable_shipping"):
        shipping_tenant_resp = (
            db.table("tenants").select("business_info").eq("id", tenant_id).maybe_single().execute()
        )
        if shipping_tenant_resp.data:
            shipping_cents = _apply_shipping_rules(
                zip_code, subtotal_cents, shipping_tenant_resp.data.get("business_info", {})
            )

    total_cents = subtotal_cents + shipping_cents

    order_payload: dict[str, Any] = {
        "tenant_id": tenant_id,
        "total_cents": total_cents,
        "items": items_resolved,
        "customer_info": {"name": customer_name, "phone": customer_phone},
        "payment_status": "pending",
    }
    if conversation_id:
        order_payload["conversation_id"] = conversation_id
    if zip_code:
        order_payload["shipping_data"] = {"zip": zip_code, "cost_cents": shipping_cents}

    order_resp = db.table("orders").insert(order_payload).execute()
    # .insert() returns a list — [0] is intentional (contrast with .maybe_single() above)
    order_id: str | None = order_resp.data[0]["id"] if order_resp.data else None

    return {
        "order_id": order_id,
        "subtotal": subtotal_cents / 100,
        "shipping": shipping_cents / 100,
        "total": total_cents / 100,
        "items_resolved": items_resolved,
        "currency": "BRL",
    }


async def execute_check_availability(tenant_id: str, params: dict, db) -> dict:
    target_date_str: str = params["date"]
    try:
        target_date = date.fromisoformat(target_date_str)
    except ValueError:
        return {"error": "Data inválida. Use o formato YYYY-MM-DD."}

    # Verificação de data no passado
    if target_date < date.today():
        return {"error": "Data no passado não é permitida."}

    tenant_resp = (
        db.table("tenants").select("business_info").eq("id", tenant_id).maybe_single().execute()
    )
    if not tenant_resp.data:
        return {"error": "Configurações do negócio não encontradas."}

    business_info: dict = tenant_resp.data.get("business_info", {})
    slot_duration: int = int(business_info.get("slot_duration_min", 30))

    # Verificação de slot_duration
    if slot_duration <= 0:
        return {"error": "Duração do slot inválida. Deve ser maior que 0."}

    day_names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    day_key = day_names[target_date.weekday()]
    hours: dict = business_info.get("hours", {})
    day_hours = hours.get(day_key) or hours.get(str(target_date.weekday()))

    if not day_hours:
        return {"available_slots": [], "message": "Negócio fechado nesta data."}

    open_h, open_m = map(int, day_hours.get("open", "09:00").split(":"))
    close_h, close_m = map(int, day_hours.get("close", "18:00").split(":"))

    all_slots: list[str] = []
    cursor = datetime(target_date.year, target_date.month, target_date.day, open_h, open_m)
    end_dt = datetime(target_date.year, target_date.month, target_date.day, close_h, close_m)
    while cursor < end_dt:
        all_slots.append(cursor.strftime("%H:%M"))
        cursor += timedelta(minutes=slot_duration)

    day_start = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)

    booked_resp = (
        db.table("appointments")
        .select("scheduled_at, duration_min")
        .eq("tenant_id", tenant_id)
        .gte("scheduled_at", day_start.isoformat())
        .lt("scheduled_at", day_end.isoformat())
        .in_("status", ["confirmed", "pending"])
        .execute()
    )

    booked_slots: set[str] = set()
    for appt in booked_resp.data or []:
        appt_dt = datetime.fromisoformat(appt["scheduled_at"].replace("Z", "+00:00"))
        # Slots are generated as naive local times (HH:MM from business_info.hours).
        # scheduled_at is stored in UTC. We compare using UTC HH:MM, so the
        # business owner must configure working_hours in UTC as well.
        # TODO v1.1: add tenant timezone field and convert properly.
        booked_slots.add(appt_dt.strftime("%H:%M"))

    available = [s for s in all_slots if s not in booked_slots]
    return {
        "date": target_date_str,
        "available_slots": available,
        "slot_duration_min": slot_duration,
    }


async def execute_book_appointment(tenant_id: str, params: dict, db) -> dict:
    target_date_str: str = params["date"]
    time_str: str = params["time"]
    customer_name: str = params["customer_name"]
    customer_phone: str = params["customer_phone"]
    notes: str = params.get("notes", "")
    catalog_id: str | None = params.get("catalog_id")

    # Revalidate slot to prevent race conditions
    availability = await execute_check_availability(tenant_id, {"date": target_date_str}, db)
    if "error" in availability:
        return availability
    if time_str not in availability.get("available_slots", []):
        return {"error": f"Horário {time_str} em {target_date_str} não está mais disponível."}

    try:
        target_date = date.fromisoformat(target_date_str)
        h, m = map(int, time_str.split(":"))
        scheduled_at = datetime(
            target_date.year, target_date.month, target_date.day, h, m, tzinfo=timezone.utc
        )
    except (ValueError, TypeError):
        return {"error": "Data ou horário inválido."}

    appt_payload: dict[str, Any] = {
        "tenant_id": tenant_id,
        "scheduled_at": scheduled_at.isoformat(),
        "duration_min": availability.get("slot_duration_min", 30),
        "customer_info": {"name": customer_name, "phone": customer_phone, "notes": notes},
        "status": "confirmed",
    }
    if catalog_id:
        appt_payload["catalog_id"] = catalog_id

    appt_resp = db.table("appointments").insert(appt_payload).execute()
    if not appt_resp.data:
        return {"error": "Falha ao registrar agendamento. Tente novamente."}

    appt = appt_resp.data[0]

    db.table("notifications").insert(
        {
            "tenant_id": tenant_id,
            "type": "appointment",
            "payload": {
                "appointment_id": appt["id"],
                "scheduled_at": scheduled_at.isoformat(),
                "customer_name": customer_name,
                "customer_phone": customer_phone,
            },
        }
    ).execute()

    return {
        "success": True,
        "appointment_id": appt["id"],
        "scheduled_at": f"{target_date_str} às {time_str}",
        "message": f"Agendamento confirmado para {target_date_str} às {time_str}.",
    }


async def execute_generate_checkout(tenant_id: str, params: dict, db) -> dict:
    order_id: str = params["order_id"]

    order_resp = (
        db.table("orders")
        .select("*")
        .eq("id", order_id)
        .eq("tenant_id", tenant_id)
        .maybe_single()
        .execute()
    )
    if not order_resp.data:
        return {"error": "Pedido não encontrado ou não pertence a este negócio."}
    order = order_resp.data

    tenant_resp = (
        db.table("tenants")
        .select("payment_config, display_name")
        .eq("id", tenant_id)
        .maybe_single()
        .execute()
    )
    if not tenant_resp.data:
        return {"error": "Configuração de pagamento não encontrada."}

    payment_config: dict = tenant_resp.data.get("payment_config") or {}
    mp_access_token: str | None = payment_config.get("mp_access_token")
    if not mp_access_token:
        return {"error": "Pagamento não configurado para este negócio. Contate o responsável."}

    import mercadopago  # lazy import — only needed when flag is on

    sdk = mercadopago.SDK(mp_access_token)
    customer_info: dict = order.get("customer_info", {})

    preference_items = [
        {
            "title": item["name"],
            "quantity": item["qty"],
            "unit_price": item["unit_price_cents"] / 100,
            "currency_id": "BRL",
        }
        for item in order.get("items", [])
    ]

    pref_resp = sdk.preference().create(
        {
            "items": preference_items,
            "payer": {
                "name": customer_info.get("name", ""),
                "phone": {"number": customer_info.get("phone", "")},
            },
            "payment_methods": {"installments": 1},
            "external_reference": order_id,
        }
    )

    if pref_resp["status"] not in (200, 201):
        return {"error": f"Falha ao gerar link de pagamento: {pref_resp.get('response')}"}

    preference = pref_resp["response"]
    checkout_url: str = preference.get("init_point", "")
    payment_ref: str = preference.get("id", "")

    db.table("orders").update(
        {"payment_ref": payment_ref, "checkout_url": checkout_url}
    ).eq("id", order_id).eq("tenant_id", tenant_id).execute()

    db.table("notifications").insert(
        {
            "tenant_id": tenant_id,
            "type": "order",
            "payload": {
                "order_id": order_id,
                "total": order["total_cents"] / 100,
                "customer_name": customer_info.get("name"),
                "checkout_url": checkout_url,
            },
        }
    ).execute()

    return {
        "success": True,
        "order_id": order_id,
        "checkout_url": checkout_url,
        "payment_ref": payment_ref,
        "total": order["total_cents"] / 100,
        "message": "Link de pagamento gerado com sucesso!",
    }


async def execute_calculate_shipping(tenant_id: str, params: dict, db) -> dict:
    zip_code: str = params["zip_code"]
    items_total_cents: int = int(params["items_total_cents"])

    tenant_resp = (
        db.table("tenants").select("business_info").eq("id", tenant_id).maybe_single().execute()
    )
    if not tenant_resp.data:
        return {"error": "Configurações de frete não encontradas."}

    cost = _apply_shipping_rules(
        zip_code, items_total_cents, tenant_resp.data.get("business_info", {})
    )
    return {
        "zip_code": zip_code,
        "shipping_cost": cost / 100,
        "shipping_cost_cents": cost,
        "free_shipping": cost == 0,
    }


async def execute_human_handoff(
    tenant_id: str, params: dict, db, conversation_id: str
) -> dict:
    reason: str = params["reason"]

    db.table("conversations").update({"status": "awaiting_human"}).eq(
        "id", conversation_id
    ).eq("tenant_id", tenant_id).execute()

    db.table("notifications").insert(
        {
            "tenant_id": tenant_id,
            "type": "handoff",
            "payload": {"conversation_id": conversation_id, "reason": reason},
        }
    ).execute()

    return {
        "success": True,
        "message": "O atendente foi notificado e assumirá a conversa em breve. Aguarde.",
    }


# ─────────────────────────────────────────────────────────────
# Dispatcher
# ─────────────────────────────────────────────────────────────

async def dispatch_tool(
    tool_name: str,
    tool_args: dict,
    tenant_id: str,
    conversation_id: str,
    db,
    feature_flags: dict,
) -> str:
    """Execute a tool call and return the result as a JSON string for the OpenAI message."""
    try:
        if tool_name == "get_catalog":
            result = await execute_get_catalog(tenant_id, db)
        elif tool_name == "calculate_order":
            result = await execute_calculate_order(tenant_id, tool_args, db, feature_flags, conversation_id)
        elif tool_name == "check_availability":
            result = await execute_check_availability(tenant_id, tool_args, db)
        elif tool_name == "book_appointment":
            result = await execute_book_appointment(tenant_id, tool_args, db)
        elif tool_name == "generate_checkout":
            result = await execute_generate_checkout(tenant_id, tool_args, db)
        elif tool_name == "calculate_shipping":
            result = await execute_calculate_shipping(tenant_id, tool_args, db)
        elif tool_name == "human_handoff":
            result = await execute_human_handoff(tenant_id, tool_args, db, conversation_id)
        else:
            result = {"error": f"Ferramenta '{tool_name}' não reconhecida."}
    except Exception as exc:
        result = {"error": f"Erro interno ao executar '{tool_name}': {exc}"}

    return json.dumps(result, ensure_ascii=False, default=str)
