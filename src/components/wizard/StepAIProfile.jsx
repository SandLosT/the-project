import { Bot, MessageSquare } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/input'
import { cn } from '@/lib/utils'

const TONES = [
  {
    value: 'formal',
    label: 'Formal',
    description: 'Profissional e preciso. Ideal para clínicas, escritórios e serviços B2B.',
    example: '"Prezado cliente, como posso auxiliá-lo hoje?"',
  },
  {
    value: 'friendly',
    label: 'Amigável',
    description: 'Caloroso e acessível. Funciona bem para a maioria dos negócios.',
    example: '"Oi! Que bom ter você aqui. Posso ajudar?"',
  },
  {
    value: 'casual',
    label: 'Casual',
    description: 'Descontraído e próximo. Ótimo para varejo jovem e delivery.',
    example: '"E aí! O que você tá precisando hoje?"',
  },
  {
    value: 'playful',
    label: 'Divertido',
    description: 'Leve e com personalidade. Perfeito para marcas com identidade forte.',
    example: '"Chegou a hora de pedir! 🎉 O que vai ser?"',
  },
]

/**
 * Step 2 — AI Attendant Profile
 * Fields: AI name, tone of voice (picker), custom system prompt context.
 */
export function StepAIProfile({ data, updateField }) {
  return (
    <section className="flex flex-col gap-8">

      {/* Heading */}
      <div>
        <h2 className="text-heading text-surface-900">Perfil do assistente de IA</h2>
        <p className="mt-1.5 text-small text-surface-500">
          Configure a identidade e o tom com que a IA vai conversar com seus clientes.
        </p>
      </div>

      <div className="flex flex-col gap-8">

        {/* AI Name */}
        <div className="field">
          <Label htmlFor="aiName" className="flex items-center gap-1.5">
            <Bot className="h-3.5 w-3.5 text-surface-400" />
            Nome do assistente
          </Label>
          <Input
            id="aiName"
            type="text"
            placeholder="Ex.: João, Mia, Assistente…"
            value={data.aiName}
            onChange={(e) => updateField('aiName', e.target.value)}
            autoFocus
            maxLength={40}
          />
          <span className="field-hint">
            Nome com o qual a IA vai se apresentar no WhatsApp.
          </span>
        </div>

        {/* Tone Picker */}
        <div className="field">
          <Label className="flex items-center gap-1.5">
            <MessageSquare className="h-3.5 w-3.5 text-surface-400" />
            Tom de voz
          </Label>
          <div className="mt-1 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {TONES.map((tone) => {
              const isSelected = data.tone === tone.value
              return (
                <button
                  key={tone.value}
                  type="button"
                  onClick={() => updateField('tone', tone.value)}
                  className={cn(
                    'text-left rounded-lg border px-4 py-3.5 transition-all duration-150',
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1',
                    isSelected
                      ? 'border-brand bg-brand-muted'
                      : 'border-surface-200 bg-white hover:border-surface-300 hover:bg-surface-50'
                  )}
                  aria-pressed={isSelected}
                >
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <span className={cn(
                      'text-small font-semibold',
                      isSelected ? 'text-brand' : 'text-surface-800'
                    )}>
                      {tone.label}
                    </span>
                    {isSelected && (
                      <span className="h-2 w-2 rounded-full bg-brand shrink-0" />
                    )}
                  </div>
                  <p className="text-caption text-surface-500 leading-snug">
                    {tone.description}
                  </p>
                  <p className="mt-2 text-caption text-surface-400 italic leading-snug">
                    {tone.example}
                  </p>
                </button>
              )
            })}
          </div>
        </div>

        {/* Custom prompt context */}
        <div className="field">
          <Label htmlFor="systemPrompt">
            Instruções específicas{' '}
            <span className="font-normal text-surface-400">(opcional)</span>
          </Label>
          <Textarea
            id="systemPrompt"
            placeholder={`Ex.: Nunca ofereça desconto sem aprovação do gerente.\nSe o cliente perguntar sobre prazo de entrega, informe que é de 30 a 60 minutos.`}
            value={data.systemPrompt}
            onChange={(e) => updateField('systemPrompt', e.target.value)}
            rows={5}
            maxLength={1200}
          />
          <span className="field-hint">
            Regras de negócio, restrições e contexto adicional. A IA seguirá essas
            instruções em todas as conversas.{' '}
            <span className="text-surface-700 font-medium">
              Máx. 1.200 caracteres.
            </span>
          </span>
        </div>

      </div>
    </section>
  )
}
