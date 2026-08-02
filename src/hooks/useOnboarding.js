import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import { parseBRL } from '@/lib/utils'
import { api } from '@/lib/api'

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
    { id: crypto.randomUUID(), name: '', price: '', type: 'service', description: '', sale_unit: 'unit', min_fraction_grams: null },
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
  const { refreshTenant } = useAuth()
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
        { id: crypto.randomUUID(), name: '', price: '', type: 'service', description: '', sale_unit: 'unit', min_fraction_grams: null },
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
    setSubmitError('')
    setStep((s) => Math.min(s + 1, TOTAL_STEPS))
  }

  function prevStep() {
    setSubmitError('')
    setStep((s) => Math.max(s - 1, 1))
  }

  // ─── Backend provisioning ────────────────────────────────────────────────
  //
  // Executed only on Step 4 completion.
  // All validation, normalization, and DB writes happen server-side.

  async function submitOnboarding() {
    setSubmitting(true)
    setSubmitError('')

    try {
      const phoneDigits = digitsOnly(data.whatsappPhone)

      const payload = {
        business_name:     data.businessName.trim(),
        slug:              data.slug,
        business_category: data.businessCategory,
        whatsapp_phone:    phoneDigits ? `+55${phoneDigits}` : '',
        ai_name:           data.aiName.trim(),
        tone:              data.tone,
        system_prompt:     data.systemPrompt.trim(),
        feature_flags:     data.featureFlags,
        catalog: data.catalogItems
          .filter((item) => item.name.trim())
          .map((item) => {
            const isFractional = item.sale_unit === 'kg' || item.sale_unit === 'g'
            return {
              name:               item.name.trim(),
              description:        item.description.trim(),
              price_cents:        Math.round(parseBRL(item.price) * 100),
              type:               item.type,
              sale_unit:          item.sale_unit,
              min_fraction_grams: isFractional
                ? (parseInt(item.min_fraction_grams, 10) || null)
                : null,
            }
          }),
      }

      await api.post('/api/v1/tenants', payload)

      // Sync AuthContext BEFORE navigating.
      // Without this, `tenant` stays null in the current session (the useEffect
      // in AuthContext only re-runs on user change, not on tenant creation).
      // TenantRoute would see null → bounce back to /onboarding → 409 on retry.
      await refreshTenant()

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
