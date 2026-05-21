import { Plus, Trash2, Package, Scissors } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const TYPE_OPTIONS = [
  { value: 'service', label: 'Serviço', Icon: Scissors },
  { value: 'product', label: 'Produto', Icon: Package },
]

// Single source of truth for column geometry. Header and rows reference the
// same template so they can never drift out of alignment.
const GRID = 'grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,1fr)_184px_148px_44px] sm:items-center sm:gap-4'

// Uniform control height — every field in a row shares it so baselines align.
const CTRL = 'h-11'

/**
 * Step 3 — Catalog Seeding
 * Inline editable table. One row = one catalog item. No card nesting:
 * rows separated by a single divider; columns governed by one shared grid.
 */
export function StepCatalog({ data, updateCatalogItem, addCatalogItem, removeCatalogItem }) {
  const items = data.catalogItems

  return (
    <section className="flex flex-col gap-8">

      {/* Heading */}
      <div>
        <h2 className="text-heading text-surface-900">Catálogo inicial</h2>
        <p className="mt-1.5 text-small text-surface-500">
          Adicione seus primeiros produtos ou serviços. A IA usará essas informações
          para responder sobre preços e disponibilidade. O catálogo completo pode ser
          editado no painel depois.
        </p>
      </div>

      <div>
        {/* Column headers — desktop only */}
        <div className={cn(GRID, 'hidden sm:grid pb-2.5 border-b border-surface-200')}>
          <span className="text-caption font-medium uppercase tracking-wide text-surface-500">Nome</span>
          <span className="text-caption font-medium uppercase tracking-wide text-surface-500">Tipo</span>
          <span className="text-caption font-medium uppercase tracking-wide text-surface-500">Preço</span>
          <span aria-hidden />
        </div>

        {/* Rows */}
        <ul className="divide-y divide-surface-100">
          {items.map((item, index) => (
            <li key={item.id} className={cn(GRID, 'py-4')}>

              {/* Name */}
              <div className="field">
                <span className="sm:hidden field-label">Nome</span>
                <input
                  type="text"
                  placeholder={index === 0 ? 'Ex.: Corte masculino' : 'Nome do item'}
                  value={item.name}
                  onChange={(e) => updateCatalogItem(item.id, 'name', e.target.value)}
                  maxLength={80}
                  aria-label={`Nome do item ${index + 1}`}
                  className={cn('input-base', CTRL)}
                />
              </div>

              {/* Type toggle */}
              <div className="field">
                <span className="sm:hidden field-label">Tipo</span>
                <TypeToggle
                  value={item.type}
                  onChange={(v) => updateCatalogItem(item.id, 'type', v)}
                />
              </div>

              {/* Price */}
              <div className="field">
                <span className="sm:hidden field-label">Preço</span>
                <div className={cn(
                  'flex items-stretch rounded-md border border-surface-200 overflow-hidden transition-all',
                  'focus-within:border-brand focus-within:ring-1 focus-within:ring-brand',
                  CTRL
                )}>
                  <span className="flex items-center select-none px-2.5 text-small text-surface-400 bg-surface-50 border-r border-surface-200">
                    R$
                  </span>
                  <input
                    type="text"
                    inputMode="decimal"
                    placeholder="0,00"
                    value={item.price}
                    onChange={(e) => updateCatalogItem(item.id, 'price', e.target.value)}
                    aria-label={`Preço do item ${index + 1}`}
                    className="w-full min-w-0 bg-white px-3 text-small text-surface-900 outline-none placeholder:text-surface-300"
                  />
                </div>
              </div>

              {/* Remove */}
              <div className="flex sm:justify-center">
                <button
                  type="button"
                  onClick={() => removeCatalogItem(item.id)}
                  disabled={items.length === 1}
                  aria-label={`Remover item ${index + 1}`}
                  className={cn(
                    'flex w-11 items-center justify-center rounded-md transition-colors shrink-0',
                    CTRL,
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1',
                    items.length === 1
                      ? 'text-surface-200 cursor-not-allowed'
                      : 'text-surface-400 hover:text-red-500 hover:bg-red-50'
                  )}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

            </li>
          ))}
        </ul>

        {/* Add row */}
        <div className="pt-3">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={addCatalogItem}
            className="gap-1.5 text-brand hover:bg-brand-muted hover:text-brand"
          >
            <Plus className="h-4 w-4" />
            Adicionar item
          </Button>
        </div>
      </div>

      <p className="text-caption text-surface-400">
        Itens sem nome são ignorados. Você pode pular esta etapa e cadastrar o
        catálogo completo no painel.
      </p>

    </section>
  )
}

// ─── Type Toggle ─────────────────────────────────────────────────────────────
// Fixed-width segmented control. Each segment is an equal flex-basis so the
// label + icon never overlap regardless of column width.

function TypeToggle({ value, onChange }) {
  return (
    <div
      role="group"
      aria-label="Tipo do item"
      className={cn('flex w-full overflow-hidden rounded-md border border-surface-200', CTRL)}
    >
      {TYPE_OPTIONS.map(({ value: v, label, Icon }, i) => {
        const active = value === v
        return (
          <button
            key={v}
            type="button"
            onClick={() => onChange(v)}
            aria-pressed={active}
            className={cn(
              'flex flex-1 items-center justify-center gap-1.5 whitespace-nowrap',
              'text-caption font-medium transition-colors',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand',
              i === 0 && 'border-r border-surface-200',
              active
                ? 'bg-brand text-white'
                : 'bg-white text-surface-500 hover:bg-surface-50'
            )}
          >
            <Icon className="h-3.5 w-3.5 shrink-0" />
            {label}
          </button>
        )
      })}
    </div>
  )
}
