import { cva } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const buttonVariants = cva(
  // Base — all variants share these
  'inline-flex items-center justify-center gap-2 rounded-md text-small font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1 disabled:pointer-events-none disabled:opacity-40',
  {
    variants: {
      variant: {
        primary:  'bg-brand text-white hover:bg-brand-hover active:bg-brand-hover',
        outline:  'border border-surface-200 bg-white text-surface-800 hover:bg-surface-50 hover:border-surface-300',
        ghost:    'text-surface-700 hover:bg-surface-50 hover:text-surface-900',
        danger:   'bg-red-600 text-white hover:bg-red-700',
        brand_outline: 'border border-brand text-brand bg-transparent hover:bg-brand-muted',
      },
      size: {
        sm:  'h-8  px-3 text-caption',
        md:  'h-10 px-4 text-small',
        lg:  'h-11 px-6 text-body',
        icon:'h-9  w-9',
      },
    },
    defaultVariants: {
      variant: 'primary',
      size: 'md',
    },
  }
)

export function Button({ className, variant, size, children, ...props }) {
  return (
    <button className={cn(buttonVariants({ variant, size }), className)} {...props}>
      {children}
    </button>
  )
}
