"""
Guardian Control Tower — FastAPI entry point.

Message flow:
  WhatsApp Cloud API → POST /webhook/whatsapp
    → identify tenant by whatsapp_phone_id
    → load ai_config, feature_flags, business_info, conversation history
    → build tool list dynamically (feature_flags filter)
    → OpenAI tool-calling loop (AI never writes to DB directly)
    → send reply via WhatsApp Cloud API
    → persist messages for audit
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

import httpx
import sentry_sdk
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI
from pydantic import BaseModel

from database import get_db
from tools import build_tools, dispatch_tool

load_dotenv()

# ─────────────────────────────────────────────────────────────
# Environment & clients
# ─────────────────────────────────────────────────────────────

WHATSAPP_TOKEN: str = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_VERIFY_TOKEN: str = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET: str = os.environ.get("WHATSAPP_APP_SECRET", "")
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
DEBUG_ENABLED: bool = os.environ.get("GUARDIAN_DEBUG", "").lower() == "true"

_SENTRY_DSN = os.environ.get("SENTRY_DSN")
if _SENTRY_DSN:
    sentry_sdk.init(dsn=_SENTRY_DSN, traces_sample_rate=0.1)

logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","msg":%(message)s}',
)
log = logging.getLogger("guardian")

app = FastAPI(title="Guardian Control Tower", version="1.0.0")

# CORS — allow only the PWA origin; webhook routes are machine-to-machine
_PWA_ORIGIN = os.environ.get("PWA_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[_PWA_ORIGIN],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

# Mount API routers
from api.auth import router as auth_router
from api.catalog import router as catalog_router
from api.orders import router as orders_router
from api.tenants import router as tenants_router

_API_PREFIX = "/api/v1"
app.include_router(auth_router,    prefix=_API_PREFIX)
app.include_router(tenants_router, prefix=_API_PREFIX)
app.include_router(catalog_router, prefix=_API_PREFIX)
app.include_router(orders_router,  prefix=_API_PREFIX)

# Debug router — only functional when GUARDIAN_DEBUG=true; no /api/v1 prefix
# so it is visually distinct from the versioned production API.
if DEBUG_ENABLED:
    from api.debug import router as debug_router
    app.include_router(debug_router)  # exposes POST /debug/chat

openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

WHATSAPP_API_BASE = "https://graph.facebook.com/v25.0"
MODEL = "gpt-4o-mini"
MAX_HISTORY_MESSAGES = 12
MAX_TOOL_ROUNDS = 5

# ─────────────────────────────────────────────────────────────
# System prompt — static head maximises OpenAI prompt cache hits
# ─────────────────────────────────────────────────────────────

_STATIC_PROMPT = """\
Você é um assistente de IA para negócios no WhatsApp, parte do sistema Guardian.

REGRAS FUNDAMENTAIS:
1. Você NUNCA escreve diretamente no banco de dados. Toda ação (pedido, agendamento, pagamento) DEVE ser realizada pelas ferramentas disponíveis.
2. NUNCA invente preços, horários ou disponibilidade — use sempre as ferramentas para obter dados reais do sistema.
3. Responda SOMENTE em português do Brasil.
4. Mensagens curtas e objetivas — WhatsApp não é e-mail.
5. Ao listar produtos ou horários, use bullets simples.
6. Confirme os dados com o cliente antes de finalizar qualquer pedido ou agendamento.
7. Preços sempre no formato: R$ X,XX

QUANDO USAR human_handoff (obrigatório):
- Cliente solicita explicitamente falar com um humano.
- Reclamação grave ou cliente muito insatisfeito.
- Dúvida sobre devolução, garantia ou contrato.
- Situação que a IA não consegue resolver com as ferramentas disponíveis.

PRIMEIRA MENSAGEM DE CLIENTE NOVO:
Inclua ao final: "ℹ️ Ao continuar, você concorda que suas mensagens são processadas para fins de atendimento."
"""


def _build_system_prompt(tenant: dict) -> str:
    """Combine static prompt with dynamic tenant-specific section."""
    ai_cfg: dict = tenant.get("ai_config", {})
    biz: dict = tenant.get("business_info", {})
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")

    dynamic = f"""
---
IDENTIDADE DO ASSISTENTE:
- Nome: {ai_cfg.get("name", "Assistente")}
- Personalidade: {ai_cfg.get("personality", "amigável e prestativo")}
- Negócio: {tenant.get("display_name", "")}
- Data/hora: {now}

INSTRUÇÕES ESPECÍFICAS:
{ai_cfg.get("system_prompt", "(nenhuma instrução adicional configurada)")}

INFORMAÇÕES DO NEGÓCIO:
{json.dumps(biz, ensure_ascii=False, indent=2)}
"""
    return _STATIC_PROMPT + dynamic


# ─────────────────────────────────────────────────────────────
# WhatsApp Cloud API helpers
# ─────────────────────────────────────────────────────────────

async def send_whatsapp_message(phone_number_id: str, to: str, text: str) -> None:
    url = f"{WHATSAPP_API_BASE}/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, headers=headers, json=payload)

    try:
        resp_body: dict = resp.json()
    except Exception:
        resp_body = {"raw": resp.text}

    if resp.status_code >= 400:
        log.error(json.dumps({
            "event": "whatsapp_send_error",
            "status": resp.status_code,
            "to": to,
            "body": resp_body,
        }))
        return

    # v25.0 returns messages[0].id — capture it for delivery tracing
    message_id: str = (
        resp_body.get("messages", [{}])[0].get("id", "")
    )
    log.info(json.dumps({
        "event": "whatsapp_message_sent",
        "status": resp.status_code,
        "to": to,
        "message_id": message_id,
    }))


def _verify_signature(raw_body: bytes, signature_header: str) -> bool:
    """Validate X-Hub-Signature-256 from Meta before any processing."""
    if not signature_header.startswith("sha256="):
        return False
    digest = hmac.new(WHATSAPP_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", signature_header)


# ─────────────────────────────────────────────────────────────
# Database helpers — tenant_id on every query, no cross-tenant leakage
# ─────────────────────────────────────────────────────────────

def _get_tenant(phone_number_id: str, db) -> dict | None:
    try:
        resp = (
            db.table("tenants")
            .select("*")
            .eq("whatsapp_phone_id", phone_number_id)
            .eq("status", "active")
            .execute()
        )
        return resp.data[0] if resp.data else None
    except Exception as exc:
        log.error(json.dumps({"event": "get_tenant_error", "phone_number_id": phone_number_id, "error": str(exc)}))
        return None


def _get_or_create_conversation(tenant_id: str, customer_phone: str, db) -> dict:
    resp = (
        db.table("conversations")
        .select("*")
        .eq("tenant_id", tenant_id)
        .eq("customer_phone", customer_phone)
        .execute()
    )
    if resp.data:
        return resp.data[0]

    new_resp = db.table("conversations").insert({
        "tenant_id": tenant_id,
        "customer_phone": customer_phone,
        "status": "ai_handling",
    }).execute()

    if not new_resp.data:
        raise RuntimeError(f"Failed to create conversation for tenant={tenant_id} phone={customer_phone}")

    return new_resp.data[0]


def _load_history(conversation_id: str, tenant_id: str, db) -> list[dict]:
    """
    Load the last N messages and reconstruct the OpenAI message format.
    Tool messages store their tool_call_id in the `tool_name` DB column.
    """
    resp = (
        db.table("messages")
        .select("role, content, tool_calls, tool_name")
        .eq("conversation_id", conversation_id)
        .eq("tenant_id", tenant_id)
        .order("created_at", desc=False)
        .limit(MAX_HISTORY_MESSAGES)
        .execute()
    )

    messages: list[dict] = []
    for row in resp.data or []:
        role = row["role"]
        if role == "tool":
            messages.append({
                "role": "tool",
                "tool_call_id": row.get("tool_name", ""),
                "content": row.get("content", ""),
            })
        elif role == "assistant" and row.get("tool_calls"):
            msg: dict[str, Any] = {"role": "assistant", "content": row.get("content")}
            msg["tool_calls"] = row["tool_calls"]
            messages.append(msg)
        else:
            messages.append({"role": role, "content": row.get("content", "")})
    return messages


def _persist_messages(
    new_messages: list[dict], conversation_id: str, tenant_id: str, db
) -> None:
    records = []
    for msg in new_messages:
        record: dict[str, Any] = {
            "tenant_id": tenant_id,
            "conversation_id": conversation_id,
            "role": msg["role"],
            "content": msg.get("content"),
        }
        if "tool_calls" in msg:
            record["tool_calls"] = msg["tool_calls"]
        if msg["role"] == "tool":
            record["tool_name"] = msg.get("tool_call_id", "")
        records.append(record)

    if records:
        db.table("messages").insert(records).execute()

    db.table("conversations").update(
        {"last_message_at": datetime.now(timezone.utc).isoformat()}
    ).eq("id", conversation_id).execute()


# ─────────────────────────────────────────────────────────────
# Guardian AI loop
# ─────────────────────────────────────────────────────────────

async def run_guardian(
    tenant: dict,
    conversation: dict,
    customer_message: str,
    db,
) -> str:
    """
    Core orchestration loop:
      1. Load history.
      2. Call OpenAI with dynamically built tool list.
      3. Execute any tool_calls locally (tenant_id injected by backend).
      4. Repeat until OpenAI produces a final text response.
      5. Persist all new messages for audit.
    """
    tenant_id: str = tenant["id"]
    conversation_id: str = conversation["id"]
    feature_flags: dict = tenant.get("feature_flags", {})

    history = _load_history(conversation_id, tenant_id, db)
    user_msg: dict = {"role": "user", "content": customer_message}
    openai_messages = history + [user_msg]

    system_prompt = _build_system_prompt(tenant)
    tools = build_tools(feature_flags)
    new_messages: list[dict] = [user_msg]

    for _round in range(MAX_TOOL_ROUNDS):
        completion = await openai_client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": system_prompt}] + openai_messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=1024,
        )

        choice = completion.choices[0]
        response_msg = choice.message

        if choice.finish_reason == "tool_calls" and response_msg.tool_calls:
            assistant_entry: dict[str, Any] = {
                "role": "assistant",
                "content": response_msg.content,
                "tool_calls": [tc.model_dump() for tc in response_msg.tool_calls],
            }
            openai_messages.append(assistant_entry)
            new_messages.append(assistant_entry)

            for tool_call in response_msg.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments or "{}")

                log.info(json.dumps({
                    "event": "tool_call",
                    "tenant_id": tenant_id,
                    "conversation_id": conversation_id,
                    "tool": tool_name,
                    "args": tool_args,
                }))

                tool_result = await dispatch_tool(
                    tool_name=tool_name,
                    tool_args=tool_args,
                    tenant_id=tenant_id,
                    conversation_id=conversation_id,
                    db=db,
                    feature_flags=feature_flags,
                )

                tool_msg: dict = {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                }
                openai_messages.append(tool_msg)
                new_messages.append(tool_msg)

        else:
            final_text: str = (
                response_msg.content or "Desculpe, não consegui processar sua mensagem."
            )
            new_messages.append({"role": "assistant", "content": final_text})
            _persist_messages(new_messages, conversation_id, tenant_id, db)

            log.info(json.dumps({
                "event": "response_sent",
                "tenant_id": tenant_id,
                "conversation_id": conversation_id,
                "rounds": _round + 1,
                "tokens": completion.usage.model_dump() if completion.usage else {},
            }))
            return final_text

    fallback = "Desculpe, estou com dificuldades no momento. Aguarde — um atendente será notificado."
    _persist_messages(new_messages, conversation_id, tenant_id, db)
    return fallback


# ─────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────

@app.get("/webhook/whatsapp", summary="WhatsApp webhook verification")
async def whatsapp_verify(request: Request) -> Response:
    params = dict(request.query_params)
    if (
        params.get("hub.mode") == "subscribe"
        and params.get("hub.verify_token") == WHATSAPP_VERIFY_TOKEN
    ):
        log.info(json.dumps({"event": "webhook_verified"}))
        return Response(content=params.get("hub.challenge", ""), media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@app.post("/webhook/whatsapp", summary="WhatsApp incoming messages")
async def whatsapp_webhook(request: Request) -> dict:
    raw_body = await request.body()

    signature = request.headers.get("X-Hub-Signature-256", "")
    if not _verify_signature(raw_body, signature):
        log.warning(json.dumps({"event": "invalid_signature_rejected"}))
        raise HTTPException(status_code=403, detail="Invalid signature")

    payload: dict = json.loads(raw_body)

    # TODO: remover após debug — captura os POSTs de status da Meta
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    if payload.get("object") != "whatsapp_business_account":
        return {"status": "ignored"}

    db = get_db()

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value: dict = change.get("value", {})
            metadata: dict = value.get("metadata", {})
            phone_number_id: str = metadata.get("phone_number_id", "")

            for message in value.get("messages", []):
                if message.get("type") != "text":
                    continue

                customer_phone: str = message.get("from", "")
                customer_text: str = message.get("text", {}).get("body", "").strip()

                if not customer_phone or not customer_text:
                    continue

                tenant = _get_tenant(phone_number_id, db)
                if not tenant:
                    log.warning(json.dumps({
                        "event": "tenant_not_found",
                        "phone_number_id": phone_number_id,
                    }))
                    continue

                tenant_id: str = tenant["id"]
                conversation = _get_or_create_conversation(tenant_id, customer_phone, db)

                if conversation.get("status") in ("awaiting_human", "human_handling"):
                    log.info(json.dumps({
                        "event": "human_handling_skip",
                        "tenant_id": tenant_id,
                        "conversation_id": conversation["id"],
                    }))
                    continue

                log.info(json.dumps({
                    "event": "message_received",
                    "tenant_id": tenant_id,
                    "conversation_id": conversation["id"],
                    "customer_phone": customer_phone,
                }))

                try:
                    reply = await run_guardian(tenant, conversation, customer_text, db)
                except Exception:
                    log.exception(json.dumps({"event": "guardian_error", "tenant_id": tenant_id}))
                    reply = "Desculpe, ocorreu um erro temporário. Tente novamente em instantes."

                await send_whatsapp_message(phone_number_id, customer_phone, reply)

    return {"status": "ok"}


@app.get("/health", summary="Health check")
async def health() -> dict:
    return {"status": "ok", "service": "Guardian Control Tower"}


# ─────────────────────────────────────────────────────────────
# MercadoPago webhook — render-ready notification on payment confirmation
# ─────────────────────────────────────────────────────────────

def _fmt_brl(cents: int) -> str:
    """Format integer cents as Brazilian Real: 2740 → 'R$ 27,40'."""
    brl = cents / 100
    s = f"{brl:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def _fmt_brl_per_kg(cents: int) -> str:
    return f"{_fmt_brl(cents)}/kg"


def _fmt_display_qty(item: dict) -> str:
    sale_unit = item.get("sale_unit", "unit")
    if sale_unit in ("kg", "g"):
        grams: int = item.get("grams", 0)
        if grams >= 1000 and grams % 1000 == 0:
            return f"{grams // 1000} kg"
        if grams >= 1000:
            kg_str = f"{grams / 1000:.3g}".replace(".", ",")
            return f"{kg_str} kg"
        return f"{grams} g"
    return f"{item.get('qty', 1)} un"


def _build_notification_items(order_items: list[dict]) -> list[dict]:
    result = []
    for item in order_items:
        sale_unit = item.get("sale_unit", "unit")
        entry: dict = {
            "name": item.get("name", ""),
            "sale_unit": sale_unit,
            "display_qty": _fmt_display_qty(item),
            "line_total": _fmt_brl(item.get("line_total_cents", 0)),
        }
        if sale_unit in ("kg", "g"):
            entry["grams"] = item.get("grams", 0)
            entry["unit_price"] = _fmt_brl_per_kg(item.get("price_per_kg_cents", 0))
        result.append(entry)
    return result


@app.post("/webhook/mercadopago", summary="MercadoPago payment notification")
async def mercadopago_webhook(request: Request) -> dict:
    """Receives an IPN/webhook notification from MercadoPago, verifies the payment
    with the tenant's own access token, flips the order to 'paid', and writes a
    render-ready notifications row for the dashboard SSE stream."""
    try:
        body = await request.json()
    except Exception:
        return {"status": "ignored"}

    # MP sends {type: "payment", data: {id: "<payment_id>"}} (Webhooks v2)
    # or query-param ?topic=payment&id=<payment_id> (IPN legacy).
    notification_type = body.get("type") or request.query_params.get("topic", "")
    if notification_type != "payment":
        return {"status": "ignored"}

    payment_id = str(
        (body.get("data") or {}).get("id")
        or body.get("id")
        or request.query_params.get("id", "")
    )
    if not payment_id:
        return {"status": "ignored"}

    db = get_db()

    # Locate the order — external_reference is our order UUID (set at checkout creation)
    order_resp = (
        db.table("orders")
        .select("id, tenant_id, total_cents, items, customer_info")
        .eq("payment_ref", payment_id)
        .execute()
    )
    if not order_resp.data:
        # Fallback: look by external_reference in the body (MP sometimes includes it)
        ext_ref = body.get("external_reference") or (body.get("data") or {}).get("external_reference")
        if ext_ref:
            order_resp = (
                db.table("orders")
                .select("id, tenant_id, total_cents, items, customer_info")
                .eq("id", ext_ref)
                .execute()
            )
    if not order_resp.data:
        return {"status": "ignored"}

    order = order_resp.data[0]
    tenant_id: str = order["tenant_id"]
    order_id: str = order["id"]

    # Verify with MP using the tenant's own access token
    tenant_resp = (
        db.table("tenants")
        .select("payment_config")
        .eq("id", tenant_id)
        .maybe_single()
        .execute()
    )
    mp_token: str | None = (
        (tenant_resp.data or {}).get("payment_config") or {}
    ).get("mp_access_token")

    if mp_token:
        try:
            import mercadopago  # lazy import — only when flag is active
            sdk = mercadopago.SDK(mp_token)
            pay_resp = sdk.payment().get(payment_id)
            if pay_resp["status"] not in (200, 201):
                return {"status": "ignored"}
            if pay_resp["response"].get("status") != "approved":
                return {"status": "ignored"}
        except Exception:
            log.exception(json.dumps({"event": "mp_verification_error", "payment_id": payment_id}))
            return {"status": "error"}
    else:
        log.warning(json.dumps({"event": "mp_token_missing", "tenant_id": tenant_id}))
        return {"status": "ignored"}

    paid_at = datetime.now(timezone.utc)

    db.table("orders").update({
        "payment_status": "paid",
        "paid_at": paid_at.isoformat(),
    }).eq("id", order_id).eq("tenant_id", tenant_id).execute()

    customer_info: dict = order.get("customer_info") or {}
    total_cents: int = order.get("total_cents", 0)

    notification_payload: dict = {
        "order_id": order_id,
        "customer_name": customer_info.get("name", ""),
        "total": _fmt_brl(total_cents),
        "total_cents": total_cents,
        "paid_at": paid_at.isoformat(),
        "items": _build_notification_items(order.get("items") or []),
    }

    db.table("notifications").insert({
        "tenant_id": tenant_id,
        "type": "payment",
        "payload": notification_payload,
    }).execute()

    log.info(json.dumps({
        "event": "payment_confirmed",
        "tenant_id": tenant_id,
        "order_id": order_id,
        "total_cents": total_cents,
    }))

    return {"status": "ok"}


# ─────────────────────────────────────────────────────────────
# Debug endpoint — simulates WhatsApp conversation via raw HTTP.
# Use while Meta API is under review. Gate behind env flag before going live.
# ─────────────────────────────────────────────────────────────

class DebugChatRequest(BaseModel):
    tenant_slug: str
    message: str
    customer_phone: str = "+5500000000000"


class DebugChatResponse(BaseModel):
    ok: bool
    tenant: str
    tenant_id: str
    conversation_id: str
    feature_flags: dict
    reply: str
    tool_calls_made: list[dict]


@app.post(
    "/debug/chat",
    response_model=DebugChatResponse,
    summary="Simulate a WhatsApp message without Meta API (testing only)",
)
async def debug_chat(body: DebugChatRequest) -> dict:
    if not DEBUG_ENABLED:
        raise HTTPException(status_code=404, detail="Not found")
    """
    Runs the full Guardian AI + tool loop without a real WhatsApp connection.

    curl example:
        curl -X POST http://localhost:8000/debug/chat \\
          -H "Content-Type: application/json" \\
          -d '{"tenant_slug": "minha-barbearia", "message": "O que vocês vendem?"}'
    """
    db = get_db()

    resp = db.table("tenants").select("*").eq("slug", body.tenant_slug).execute()
    if not resp.data:
        raise HTTPException(status_code=404, detail=f"Tenant '{body.tenant_slug}' não encontrado.")

    tenant = resp.data[0]

    if tenant.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail=f"Tenant '{body.tenant_slug}' está com status '{tenant.get('status')}'. Ative-o primeiro.",
        )

    conversation = _get_or_create_conversation(tenant["id"], body.customer_phone, db)

    if conversation.get("status") in ("awaiting_human", "human_handling"):
        db.table("conversations").update({"status": "ai_handling"}).eq(
            "id", conversation["id"]
        ).execute()
        conversation["status"] = "ai_handling"

    log.info(json.dumps({
        "event": "debug_chat",
        "tenant_id": tenant["id"],
        "tenant_slug": body.tenant_slug,
        "conversation_id": conversation["id"],
        "message": body.message,
    }))

    reply = await run_guardian(tenant, conversation, body.message, db)

    msgs_resp = (
        db.table("messages")
        .select("role, content, tool_name, created_at")
        .eq("conversation_id", conversation["id"])
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )

    tool_calls_made: list[dict] = []
    for msg in msgs_resp.data or []:
        if msg["role"] != "tool":
            continue
        raw_content = msg.get("content", "")
        try:
            parsed = json.loads(raw_content)
        except (json.JSONDecodeError, TypeError):
            parsed = raw_content
        tool_calls_made.append({
            "tool": msg.get("tool_name", "unknown"),
            "result": parsed,
        })

    return {
        "ok": True,
        "tenant": tenant.get("display_name", ""),
        "tenant_id": tenant["id"],
        "conversation_id": conversation["id"],
        "feature_flags": tenant.get("feature_flags", {}),
        "reply": reply,
        "tool_calls_made": tool_calls_made,
    }
