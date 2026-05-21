import { CreditCard, CalendarDays, Truck, AlertCircle } from 'lucide-react'
import { Switch } from '@/components/ui/switch'

const FLAGS = [
  {
    key: 'enable_payments',
    Icon: CreditCard,
    label: 'Módulo de Vendas e Pagamentos',
    description:
      'Ativa o carrinho, cálculo de pedidos e geração de cobrança via Mercado Pago (PIX e cartão). ' +
      'Requer credenciais do Mercado Pago configuradas no dashboard.',
    dependents: [],
  },
  {
    key: 'enable_appointments',
    Icon: CalendarDays,
    label: 'Módulo de Agendamentos',
    description:
      'Permite que clientes consultem horários disponíveis e agendem serviços diretamente pelo WhatsApp. ' +
      'Ideal para barbearias, salões, clínicas e qualquer negócio com agenda.',
    dependents: [],
  },
  {
    key: 'enable_shipping',
    Icon: Truck,
    label: 'Cálculo de Frete por CEP',
    description:
      'Calcula o frete com base no CEP do cliente antes de fechar o pedido. ' +
      'Disponível apenas quando o módulo de vendas estiver ativo.',
    dependents: ['enable_payments'],
  },
]

/**
 * Step 4 — Feature Flags
 * Clean toggle list with labels, descriptions, and dependency logic.
 * No nested cards — items separated by a bottom border.
 */
export function StepFeatureFlags({ data, updateFlag }) {
  const flags = data.featureFlags

  function handleToggle(key, dependents) {
    const newValue = !flags[key]

    // If toggling off a flag that others depend on, cascade-disable dependents
    const updates = { [key]: newValue }
    if (!newValue) {
      // find all flags that list this key as a dependent
      FLAGS.forEach((f) => {
        if (f.dependents.includes(key)) {
          updates[f.key] = false
        }
      })
    }

    Object.entries(updates).forEach(([k, v]) => updateFlag(k, v))
  }

  function isDisabled(flag) {
    // A flag is disabled if any of its declared dependencies are off
    return flag.dependents.some((dep) => !flags[dep])
  }

  const anyEnabled = Object.values(flags).some(Boolean)

  return (
    <section className="flex flex-col gap-8">

      {/* Heading */}
      <div>
        <h2 className="text-heading text-surface-900">Funcionalidades</h2>
        <p className="mt-1.5 text-small text-surface-500">
          Ative apenas os módulos que seu negócio precisa. A IA só terá acesso
          às ferramentas dos módulos ligados — isso reduz erros e alucinações.
        </p>
      </div>

      {/* Toggle list */}
      <ul className="divide-y divide-surface-100">
        {FLAGS.map((flag) => {
          const disabled = isDisabled(flag)
          const checked  = flags[flag.key] && !disabled

          return (
            <li
              key={flag.key}
              className="flex items-start justify-between gap-6 py-5"
            >
              <div className="flex items-start gap-3.5 flex-1 min-w-0">
                <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-surface-200 bg-surface-50">
                  <flag.Icon className="h-4 w-4 text-surface-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-small font-medium text-surface-900">{flag.label}</p>
                  <p className="mt-1 text-caption text-surface-500 leading-snug">
                    {flag.description}
                  </p>
                  {disabled && (
                    <p className="mt-2 flex items-center gap-1 text-caption text-surface-400">
                      <AlertCircle className="h-3 w-3 shrink-0" />
                      Requer &ldquo;Módulo de Vendas&rdquo; ativado.
                    </p>
                  )}
                </div>
              </div>

              <div className="mt-0.5 shrink-0">
                <Switch
                  id={`flag-${flag.key}`}
                  checked={checked}
                  onCheckedChange={() => handleToggle(flag.key, flag.dependents)}
                  disabled={disabled}
                />
              </div>
            </li>
          )
        })}
      </ul>

      {/* Summary pill */}
      {anyEnabled && (
        <div className="rounded-lg border border-brand-border bg-brand-muted px-4 py-3">
          <p className="text-caption text-brand font-medium">
            Módulos ativos:{' '}
            {FLAGS.filter((f) => flags[f.key])
              .map((f) => f.label)
              .join(', ')}
          </p>
        </div>
      )}

      {!anyEnabled && (
        <div className="rounded-lg border border-surface-200 bg-surface-50 px-4 py-3">
          <p className="text-caption text-surface-500">
            Nenhum módulo ativado. Você pode ligar funcionalidades a qualquer momento
            no dashboard de configurações.
          </p>
        </div>
      )}

    </section>
  )
}
