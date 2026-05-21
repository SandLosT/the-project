/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    // Override default font sizes with a strict typographic scale.
    // Components must use these named keys, never arbitrary values.
    fontSize: {
      display:    ['1.875rem', { lineHeight: '2.25rem', fontWeight: '600', letterSpacing: '-0.02em' }],
      heading:    ['1.5rem',   { lineHeight: '2rem',    fontWeight: '600', letterSpacing: '-0.015em' }],
      subheading: ['1.125rem', { lineHeight: '1.75rem', fontWeight: '500' }],
      body:       ['1rem',     { lineHeight: '1.625rem' }],
      small:      ['0.875rem', { lineHeight: '1.375rem' }],
      caption:    ['0.75rem',  { lineHeight: '1.125rem', letterSpacing: '0.01em' }],
    },
    extend: {
      colors: {
        // Brand accent — Guardian green
        brand: {
          DEFAULT: '#008000',
          hover:   '#006600',
          light:   '#00a800',
          muted:   '#ecf5ec',
          border:  '#c6e0c6',
        },
        // Sophisticated neutral palette — no pure black or white
        surface: {
          0:   '#f8fafc', // near-white page background
          50:  '#f1f5f9',
          100: '#e2e8f0',
          200: '#cbd5e1',
          300: '#94a3b8',
          500: '#64748b',
          700: '#334155',
          800: '#1e293b',
          900: '#0f172a', // near-black text
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        DEFAULT: '0.5rem',
        sm:  '0.375rem',
        md:  '0.5rem',
        lg:  '0.75rem',
        xl:  '1rem',
        '2xl': '1.25rem',
      },
      boxShadow: {
        'subtle': '0 1px 3px 0 rgb(15 23 42 / 0.06), 0 1px 2px -1px rgb(15 23 42 / 0.04)',
        'card':   '0 4px 24px -4px rgb(15 23 42 / 0.08), 0 1px 3px 0 rgb(15 23 42 / 0.04)',
      },
    },
  },
  plugins: [require('@tailwindcss/forms')],
}
