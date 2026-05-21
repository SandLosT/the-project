import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '@/lib/supabase'
import { useAuth } from '@/context/AuthContext'
import { parseBRL } from '@/lib/utils'

// ─── Initial state shape ────────────────────────────────────────────────────
const INITIAL_STATE = {
  // Step 1 — Business Profile
  businessName:     '',
  slug:             '',
  businessCategory: '',          // niche-agnostic segment — sharpens AI persona
  whatsappPhone:    '',          // consumer-facing, masked: (XX) XXXXX-XXXX (national part only)

  // Step 2 — AI Attendant Profile
  aiName:       '',
  tone:         'friendly',      // 'formal' | 'friendly' | 'casual' | 'playful'
  systemPrompt: '',

  // Step 3 — Catalog Seeding
  catalogItems: [
    { id: crypto.randomUUID(), name: '', price: '', type: 'service', description: '' },
  ],

  // Step 4 — Feature Flags
  featureFlags: {
    enable_payments:     false,
    enable_appointments: false,
    enable_shipping:     false,
  },
}

const TOTAL_STEPS = 4

/** Strip every non-digit. National BR number, max 11 digits (DDD + 9). */
function digitsOnly(value) {
  return (value || '').replace(/\D/g, '').slice(0, 11)
}

// UI exposes clean tone tokens; the Python backend interpolates
// `ai_config.personality` VERBATIM into a pt-BR system prompt
// (main.py → "Personalidade: {personality}"). Translate at the payload
// boundary so the prompt reads naturally in Portuguese.
const TONE_TO_PERSONALITY = {
  formal:   'formal, profissional e preciso',
  friendly: 'amigável, caloroso e acessível',
  casual:   'descontraído e próximo, com linguagem informal',
  playful:  'divertido, leve e com personalidade marcante',
}

// Canonical business_info shape — mirrors the column default in
// 02_supabase_schema.sql. The backend reads .hours, .slot_duration_min and
// .shipping_rules at runtime, so onboarding MUST preserve this structure
// instead of overwriting the jsonb with a partial object.
function buildBusinessInfo({ category, whatsappE164 }) {
  return {
    address: null,
    hours: {},
    faq: [],
    shipping_rules: [],
    slot_duration_min: 30,
    // onboarding additions
    category,
    whatsapp_phone: whatsappE164, // readable number; the unique
                                  // whatsapp_phone_e164 column is left NULL
                                  // until real Meta provisioning
  }
}

export function useOnboarding() {
  const { user } = useAuth()
  const navigate = useNavigate()

  const [step, setStep]             = useState(1)
  const [data, setData]             = useState(INITIAL_STATE)
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')

  // ─── Field updaters ───────────────────────────────────────────────────────

  function updateField(field, value) {
    setData((prev) => ({ ...prev, [field]: value }))
  }

  function updateFlag(flag, value) {
    setData((prev) => ({
      ...prev,
      featureFlags: { ...prev.featureFlags, [flag]: value },
    }))
  }

  // ─── Catalog item helpers ─────────────────────────────────────────────────

  function addCatalogItem() {
    setData((prev) => ({
      ...prev,
      catalogItems: [
        ...prev.catalogItems,
        { id: crypto.randomUUID(), name: '', price: '', type: 'service', description: '' },
      ],
    }))
  }

  function removeCatalogItem(id) {
    setData((prev) => ({
      ...prev,
      catalogItems: prev.catalogItems.filter((item) => item.id !== id),
    }))
  }

  function updateCatalogItem(id, field, value) {
    setData((prev) => ({
      ...prev,
      catalogItems: prev.catalogItems.map((item) =>
        item.id === id ? { ...item, [field]: value } : item
      ),
    }))
  }

  // ─── Navigation ──────────────────────────────────────────────────────────

  function nextStep() {
    setStep((s) => Math.min(s + 1, TOTAL_STEPS))
  }

  function prevStep() {
    setStep((s) => Math.max(s - 1, 1))
  }

  // ─── Supabase provisioning ───────────────────────────────────────────────
  //
  // Executed only on Step 4 completion.
  // RLS policy: `tenants.owner_id = auth.uid()` — no server token needed.

  async function submitOnboarding() {
    setSubmitting(true)
    setSubmitError('')

    try {
      const phoneDigits = digitsOnly(data.whatsappPhone)
      const e164 = phoneDigits ? `+55${phoneDigits}` : ''

      // `tenants.whatsapp_phone_id` is UNIQUE and is reserved for the Meta
      // `phone_number_id` once Embedded Signup is live. We don't have that in
      // staging, and reusing the same test number across tenants collides on
      // the unique index (the bug we hit on Step 4). Synthesize a
      // guaranteed-unique sandbox token so onboarding always completes.
      // Inbound WhatsApp routing stays intentionally disabled until real
      // provisioning replaces this value.
      const sandboxPhoneId =
        `sandbox_${phoneDigits || 'na'}_${user.id.slice(0, 8)}_${crypto.randomUUID().slice(0, 8)}`

      const tenantPayload = {
        owner_id:          user.id,
        slug:              data.slug,
        display_name:      data.businessName.trim(),
        whatsapp_phone_id: sandboxPhoneId,
        // whatsapp_phone_e164 deliberately omitted (→ NULL): it is a UNIQUE
        // column and shared staging numbers would collide. Postgres allows
        // unlimited NULLs in a unique index. Real value lands at Meta provisioning.
        status:            'active',
        ai_config: {
          name:          data.aiName.trim(),
          personality:   TONE_TO_PERSONALITY[data.tone] || TONE_TO_PERSONALITY.friendly,
          system_prompt: data.systemPrompt.trim(),
        },
        business_info: buildBusinessInfo({
          category:     data.businessCategory,
          whatsappE164: e164,
        }),
        feature_flags:  data.featureFlags,
        payment_config: {},
      }

      const { data: tenant, error: tenantError } = await supabase
        .from('tenants')
        .insert(tenantPayload)
        .select('id')
        .single()

      if (tenantError) throw tenantError

      const tenantId = tenant.id

      // Seed catalog — skip rows the user left blank
      const validItems = data.catalogItems.filter((item) => item.name.trim())

      if (validItems.length > 0) {
        const catalogPayload = validItems.map((item) => ({
          tenant_id:    tenantId,
          name:         item.name.trim(),
          description:  item.description.trim(),
          price_cents:  Math.round(parseBRL(item.price) * 100),
          type:         item.type, // check: ('product','service') — UI emits exactly these
          stock_status: 'available', // check: ('available','low','out') — authoritative
          is_active:    true,
        }))

        const { error: catalogError } = await supabase
          .from('catalog')
          .insert(catalogPayload)

        if (catalogError) throw catalogError
      }

      navigate('/dashboard', { replace: true })
    } catch (err) {
      console.error('[useOnboarding] submitOnboarding error:', err)
      setSubmitError(err.message || 'Erro ao criar assistente. Tente novamente.')
    } finally {
      setSubmitting(false)
    }
  }

  return {
    step,
    data,
    totalSteps: TOTAL_STEPS,
    submitting,
    submitError,
    // Updaters
    updateField,
    updateFlag,
    addCatalogItem,
    removeCatalogItem,
    updateCatalogItem,
    // Navigation
    nextStep,
    prevStep,
    submitOnboarding,
  }
}
