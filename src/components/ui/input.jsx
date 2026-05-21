import { cn } from '@/lib/utils'

export function Input({ className, ...props }) {
  return (
    <input
      className={cn('input-base', className)}
      {...props}
    />
  )
}

export function Textarea({ className, rows = 4, ...props }) {
  return (
    <textarea
      rows={rows}
      className={cn(
        'input-base resize-none leading-relaxed',
        className
      )}
      {...props}
    />
  )
}
