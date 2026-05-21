import { Check, Zap } from 'lucide-react'
import { cn } from '@/lib/utils'

const STEPS = [
  { label: 'Negócio',  sublabel: 'Perfil'      },
  { label: 'IA',       sublabel: 'Assistente'  },
  { label: 'Catálogo', sublabel: 'Produtos'    },
  { label: 'Config',   sublabel: 'Funcionalidades' },
]

/**
 * WizardLayout
 * Wraps all four onboarding steps with a consistent chrome:
 *   - Top bar with brand + step indicator
 *   - Content area (children)
 *   - Bottom navigation bar
 *
 * No nested card abuse — structure is built on border + whitespace rhythm.
 */
export function WizardLayout({
  currentStep,
  totalSteps,
  onNext,
  onBack,
  onSubmit,
  nextDisabled,
  submitting,
  children,
}) {
  const isLastStep = currentStep === totalSteps

  return (
    <div className="min-h-screen bg-surface-0 flex flex-col">

      {/* ── Top bar ── */}
      <header className="border-b border-surface-100 bg-white">
        <div className="mx-auto flex max-w-2xl items-center justify-between px-6 py-4">
          {/* Brand */}
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand">
              <Zap className="h-4 w-4 text-white" strokeWidth={2.5} />
            </div>
            <span className="text-small font-semibold text-surface-900 tracking-tight">
              Guardian
            </span>
          </div>

          {/* Step counter (compact) */}
          <span className="text-caption text-surface-500">
            Passo {currentStep} de {totalSteps}
          </span>
        </div>
      </header>

      {/* ── Step indicator ── */}
      <div className="border-b border-surface-100 bg-white">
        <div className="mx-auto max-w-2xl px-6 py-5">
          <StepIndicator current={currentStep} steps={STEPS} />
        </div>
      </div>

      {/* ── Step content ── */}
      <main className="flex-1 mx-auto w-full max-w-2xl px-6 py-10">
        {children}
      </main>

      {/* ── Bottom navigation ── */}
      <footer className="border-t border-surface-100 bg-white">
        <div className="mx-auto flex max-w-2xl items-center justify-between px-6 py-4">
          <button
            type="button"
            onClick={onBack}
            disabled={currentStep === 1}
            className={cn(
              'text-small font-medium transition-colors',
              currentStep === 1
                ? 'text-surface-300 cursor-default'
                : 'text-surface-600 hover:text-surface-900'
            )}
          >
            ← Voltar
          </button>

          <button
            type="button"
            onClick={isLastStep ? onSubmit : onNext}
            disabled={nextDisabled || submitting}
            className={cn(
              'inline-flex items-center gap-2 rounded-md px-5 py-2.5',
              'text-small font-medium text-white transition-colors duration-150',
              'disabled:opacity-40 disabled:cursor-not-allowed',
              'bg-brand hover:bg-brand-hover active:bg-brand-hover',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1'
            )}
          >
            {submitting ? (
              <>
                <span className="h-4 w-4 rounded-full border-2 border-white border-t-transparent animate-spin" />
                Criando…
              </>
            ) : isLastStep ? (
              'Criar meu assistente →'
            ) : (
              'Próximo →'
            )}
          </button>
        </div>
      </footer>
    </div>
  )
}

// ─── Step Indicator ──────────────────────────────────────────────────────────

function StepIndicator({ current, steps }) {
  return (
    <ol className="flex items-center gap-0" aria-label="Progresso do cadastro">
      {steps.map((step, index) => {
        const n = index + 1
        const isDone   = n < current
        const isActive = n === current

        return (
          <li key={n} className="flex flex-1 items-center">
            {/* Circle */}
            <div className="flex flex-col items-center gap-1.5 shrink-0">
              <div
                className={cn(
                  'flex h-8 w-8 items-center justify-center rounded-full border-2 transition-all duration-300',
                  isDone   && 'border-brand bg-brand text-white',
                  isActive && 'border-brand bg-white text-brand',
                  !isDone && !isActive && 'border-surface-200 bg-white text-surface-400'
                )}
                aria-current={isActive ? 'step' : undefined}
              >
                {isDone ? (
                  <Check className="h-4 w-4" strokeWidth={2.5} />
                ) : (
                  <span className="text-caption font-semibold">{n}</span>
                )}
              </div>
              <span
                className={cn(
                  'text-caption leading-tight text-center',
                  isActive ? 'text-brand font-medium' : 'text-surface-400'
                )}
              >
                {step.label}
              </span>
            </div>

            {/* Connector — hidden after last item */}
            {index < steps.length - 1 && (
              <div
                className={cn(
                  'flex-1 h-px mx-2 mb-5 transition-colors duration-300',
                  isDone ? 'bg-brand' : 'bg-surface-200'
                )}
              />
            )}
          </li>
        )
      })}
    </ol>
  )
}
