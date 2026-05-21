import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

/** Merges Tailwind class strings safely, resolving conflicts. */
export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

/**
 * Derives a URL-safe slug from any string.
 * Handles Portuguese accents, spaces, and special characters.
 */
export function toSlug(value) {
  return value
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')   // strip diacritics
    .replace(/[^a-z0-9\s-]/g, '')      // keep alphanumeric + space + hyphen
    .trim()
    .replace(/[\s]+/g, '-')            // spaces → hyphens
    .replace(/-+/g, '-')               // collapse consecutive hyphens
}

/** Format a number as BRL currency string: 12.5 → "12,50" */
export function formatBRL(value) {
  return Number(value).toFixed(2).replace('.', ',')
}

/** Parse BRL string back to float: "12,50" → 12.5 */
export function parseBRL(value) {
  return parseFloat(String(value).replace(',', '.')) || 0
}
