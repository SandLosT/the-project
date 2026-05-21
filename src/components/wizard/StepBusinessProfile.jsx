import { useEffect } from 'react'
import { Building2, Link2, MessageCircle, Tag } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { toSlug } from '@/lib/utils'

/**
 * Step 1 — Business Profile
 * Fields: display name, unique slug, business category, WhatsApp number.
 *
 * The WhatsApp field is the consumer's real commercial number, not the Meta
 * phone_number_id. `+55` is rendered as a fixed prefix segment so the masked
 * input only ever holds the national part — this avoids the genuine DDD-55
 * ambiguity (DDD 55 exists in RS) that a country-code-stripping mask would hit.
 */

const CATEGORIES = [
  { value: '',                label: 'Selecione um segmento…', disabled: true },
  { value: 'beauty',          label: 'Barbearia / Salão / Estética' },
  { value: 'food',            label: 'Restaurante / Delivery / Lanchonete' },
  { value: 'retail',          label: 'Varejo / Loja / E-commerce' },
  { value: 'health',          label: 'Clínica / Consultório / Saúde' },
  { value: 'services',        label: 'Serviços / Assistência técnica' },
  { value: 'professional',    label: 'Profissional liberal / Consultoria' },
  { value: 'other',           label: 'Outro' },
]

/** Mask the national BR number progressively: (XX) XXXXX-XXXX */
function maskNationalBR(raw) {
  const d = raw.replace(/\D/g, '').slice(0, 11)
  if (d.length === 0) return ''
  if (d.length <= 2)  return `(${d}`
  if (d.length <= 6)  return `(${d.slice(0, 2)}) ${d.slice(2)}`
  if (d.length <= 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`   // landline
  return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7, 11)}`                   // mobile
}

export function StepBusinessProfile({ data, updateField }) {
  // Auto-derive slug from the business name.
  useEffect(() => {
    if (data.businessName) {
      updateField('slug', toSlug(data.businessName))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data.businessName])

  return (
    <section className="flex flex-col gap-8">

      {/* Heading */}
      <div>
        <h2 className="text-heading text-surface-900">Perfil do negócio</h2>
        <p className="mt-1.5 text-small text-surface-500">
          Essas informações identificam seu negócio dentro do Guardian.
        </p>
      </div>

      {/* Fields */}
      <div className="flex flex-col gap-6">

        {/* Business Name */}
        <div className="field">
          <Label htmlFor="businessName" className="flex items-center gap-1.5">
            <Building2 className="h-3.5 w-3.5 text-surface-400" />
            Nome do negócio
          </Label>
          <Input
            id="businessName"
            type="text"
            placeholder="Ex.: Barbearia do João"
            value={data.businessName}
            onChange={(e) => updateField('businessName', e.target.value)}
            autoFocus
            maxLength={80}
          />
          <span className="field-hint">
            Aparecerá para seus clientes na conversa do WhatsApp.
          </span>
        </div>

        {/* Slug */}
        <div className="field">
          <Label htmlFor="slug" className="flex items-center gap-1.5">
            <Link2 className="h-3.5 w-3.5 text-surface-400" />
            URL única
          </Label>
          <div className="flex items-stretch rounded-md border border-surface-200 focus-within:border-brand focus-within:ring-1 focus-within:ring-brand overflow-hidden transition-all">
            <span className="flex items-center select-none px-3 text-small text-surface-400 bg-surface-50 border-r border-surface-200 whitespace-nowrap">
              guardian.app/
            </span>
            <input
              id="slug"
              type="text"
              className="flex-1 min-w-0 bg-white px-3 py-2.5 text-small text-surface-900 outline-none placeholder:text-surface-300"
              placeholder="barbearia-do-joao"
              value={data.slug}
              onChange={(e) => updateField('slug', toSlug(e.target.value))}
              maxLength={60}
              pattern="[a-z0-9-]+"
            />
          </div>
          <span className="field-hint">
            Apenas letras minúsculas, números e hífens. Não pode ser alterado depois.
          </span>
        </div>

        {/* Business Category */}
        <div className="field">
          <Label htmlFor="businessCategory" className="flex items-center gap-1.5">
            <Tag className="h-3.5 w-3.5 text-surface-400" />
            Segmento do negócio
          </Label>
          <select
            id="businessCategory"
            value={data.businessCategory}
            onChange={(e) => updateField('businessCategory', e.target.value)}
            className="input-base appearance-none bg-white pr-10 bg-[length:1rem] bg-[right_0.75rem_center] bg-no-repeat
                       bg-[url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 fill=%22none%22 viewBox=%220 0 24 24%22 stroke=%22%2394a3b8%22 stroke-width=%222%22><path stroke-linecap=%22round%22 stroke-linejoin=%22round%22 d=%22M19 9l-7 7-7-7%22/></svg>')]"
          >
            {CATEGORIES.map((c) => (
              <option key={c.value || 'placeholder'} value={c.value} disabled={c.disabled}>
                {c.label}
              </option>
            ))}
          </select>
          <span className="field-hint">
            Ajuda a IA a adaptar o atendimento ao seu tipo de negócio.
          </span>
        </div>

        {/* WhatsApp commercial number */}
        <div className="field">
          <Label htmlFor="whatsappPhone" className="flex items-center gap-1.5">
            <MessageCircle className="h-3.5 w-3.5 text-surface-400" />
            WhatsApp comercial
          </Label>
          <div className="flex items-stretch rounded-md border border-surface-200 focus-within:border-brand focus-within:ring-1 focus-within:ring-brand overflow-hidden transition-all">
            <span className="flex items-center select-none px-3 text-small font-medium text-surface-500 bg-surface-50 border-r border-surface-200 whitespace-nowrap">
              +55
            </span>
            <input
              id="whatsappPhone"
              type="tel"
              inputMode="numeric"
              autoComplete="tel-national"
              className="flex-1 min-w-0 bg-white px-3 py-2.5 text-small text-surface-900 outline-none placeholder:text-surface-300"
              placeholder="(11) 99999-8888"
              value={data.whatsappPhone}
              onChange={(e) => updateField('whatsappPhone', maskNationalBR(e.target.value))}
            />
          </div>
          <span className="field-hint">
            Número que seus clientes usam para falar com o negócio. Você conectará
            o WhatsApp oficial no painel após o cadastro.
          </span>
        </div>

      </div>
    </section>
  )
}
