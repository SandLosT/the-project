---
name: Guardian
description: AI assistant platform for Brazilian businesses on WhatsApp
colors:
  clarity-green: "#008000"
  clarity-green-hover: "#006600"
  clarity-green-muted: "#ecf5ec"
  clarity-green-border: "#c6e0c6"
  surface-page: "#f8fafc"
  surface-raised: "#f1f5f9"
  surface-border: "#e2e8f0"
  surface-border-strong: "#cbd5e1"
  surface-muted: "#94a3b8"
  surface-secondary: "#64748b"
  surface-label: "#334155"
  surface-ink: "#0f172a"
typography:
  display:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 600
    lineHeight: "2.25rem"
    letterSpacing: "-0.02em"
  heading:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: "2rem"
    letterSpacing: "-0.015em"
  subheading:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 500
    lineHeight: "1.75rem"
  body:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: "1.625rem"
  small:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: "1.375rem"
  caption:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: "1.125rem"
    letterSpacing: "0.01em"
rounded:
  sm: "0.375rem"
  md: "0.5rem"
  lg: "0.75rem"
  xl: "1rem"
  2xl: "1.25rem"
  full: "9999px"
spacing:
  1: "0.25rem"
  2: "0.5rem"
  3: "0.75rem"
  4: "1rem"
  5: "1.25rem"
  6: "1.5rem"
  10: "2.5rem"
components:
  button-primary:
    backgroundColor: "{colors.clarity-green}"
    textColor: "#ffffff"
    rounded: "{rounded.md}"
    padding: "0 1rem"
    size: "2.5rem"
  button-primary-hover:
    backgroundColor: "{colors.clarity-green-hover}"
  button-outline:
    backgroundColor: "#ffffff"
    textColor: "{colors.surface-label}"
    rounded: "{rounded.md}"
    padding: "0 1rem"
    size: "2.5rem"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.surface-label}"
    rounded: "{rounded.md}"
    padding: "0 1rem"
    size: "2.5rem"
  button-ghost-hover:
    backgroundColor: "{colors.surface-page}"
    textColor: "{colors.surface-ink}"
  button-brand-outline:
    backgroundColor: "transparent"
    textColor: "{colors.clarity-green}"
    rounded: "{rounded.md}"
    padding: "0 1rem"
    size: "2.5rem"
  button-brand-outline-hover:
    backgroundColor: "{colors.clarity-green-muted}"
  input-default:
    backgroundColor: "#ffffff"
    textColor: "{colors.surface-ink}"
    rounded: "{rounded.md}"
    padding: "0.625rem 0.75rem"
  input-focus:
    backgroundColor: "#ffffff"
    textColor: "{colors.surface-ink}"
    rounded: "{rounded.md}"
    padding: "0.625rem 0.75rem"
---

# Design System: Guardian

## 1. Overview

**Creative North Star: "The Trusted Instrument"**

Guardian's visual system is built around the same logic as well-made professional tools: nothing is decorative, everything communicates. The surface is light, clear, and purposeful. A business owner should open this product and immediately know where to look and what to do next. Authority is earned through precision, not personality.

Density is deliberately moderate. Enough breathing room to feel premium; tight enough to signal that this is a working tool, not a portfolio. Every screen has a clear primary action. Competing visual weight is eliminated before it appears. The interface does not ask for attention — it holds it through legibility.

What this system is not: it is not a dashboard drowning in widgets. Not a consumer app with rounded blobs and joyful illustrations. Not a WhatsApp-adjacent tool that borrows the messaging app's visual language. Not a dark-mode-first developer product. The product serves business owners in daylight environments; the design follows unconditionally.

**Key Characteristics:**
- Light-first, always
- One clear primary action per surface
- Clarity Green used precisely: on actions and confirmed states only
- Inter throughout: neutral, professional, legible at every scale
- Shadows are earned, not assumed
- Portuguese-language copy, Brazilian business context

## 2. Colors: The Precision Palette

A single accent paired with a 9-step slate surface scale — restrained by doctrine, not accident.

### Primary

- **Clarity Green** (#008000): The product's only accent. Applied to primary buttons, active step indicators, on-state toggles, focus rings, and confirmed states (checkmarks, success icons). Its rarity outside interactive elements is the entire point — seeing green means "do this" or "done."
- **Clarity Green Hover** (#006600): The pressed/hover state for green elements. Darker, not lighter. Signals depth without shadow.
- **Clarity Green Muted** (#ecf5ec): The tinted fill for brand-outline button hover and success feedback backgrounds. Never used as a primary surface.
- **Clarity Green Border** (#c6e0c6): The stroke on muted green containers. Keeps green elements coherent without weight.

### Neutral

- **Ink** (#0f172a): Canonical body text and primary headings. Not black — slate-tinted at the darkest end of the scale.
- **Label** (#334155): Secondary labels, form field text, strong muted text.
- **Secondary** (#64748b): Supporting text, timestamps, metadata.
- **Muted** (#94a3b8): Captions, disabled states, subdued labels.
- **Border Strong** (#cbd5e1): Emphasized borders, input strokes at rest.
- **Border** (#e2e8f0): Default dividers, card borders, section separators.
- **Raised Surface** (#f1f5f9): Hover states, subtle section backgrounds, zebra rows.
- **Page Background** (#f8fafc): The base canvas for every screen. Not white — the faint slate tint reads as professional rather than clinical.

### Named Rules

**The Precision Rule.** Clarity Green appears only on interactive and state elements: buttons, active step circles, on-state switches, focus rings. It never decorates layout, headers, or section backgrounds. If something isn't a call to action or a confirmed state, it is not green.

**The No-Pure-Ends Rule.** Neither #000000 nor #ffffff appears anywhere. Ink is #0f172a; white backgrounds carry the system default (#f8fafc or an explicit white with border). The faint slate tint in the neutrals is the project's visual signature.

## 3. Typography

**Body & UI Font:** Inter (ui-sans-serif, system-ui, sans-serif)

A single typeface throughout — no display contrast, no serif. Inter at 400–600 weight carries all hierarchy. The pairing discipline is constraint-as-design: authority through weight and scale, not typeface personality. Negative letter-spacing on headings (-0.02em display, -0.015em heading) returns professional tightness at large sizes.

### Hierarchy

- **Display** (600, 1.875rem / 2.25rem lh, -0.02em): Page-level hero labels. Used sparingly — one per screen maximum.
- **Heading** (600, 1.5rem / 2rem lh, -0.015em): Section headings, card titles, modal headers.
- **Subheading** (500, 1.125rem / 1.75rem lh): Step titles, card subtitles, callout leads.
- **Body** (400, 1rem / 1.625rem lh): Primary reading text. Cap line length at 65–75ch for prose blocks.
- **Small** (400, 0.875rem / 1.375rem lh): Supporting text, form hints, metadata rows.
- **Caption** (400, 0.75rem / 1.125rem lh, +0.01em): Labels, timestamps, step indicators, fine print.

### Named Rules

**The Named-Scale Rule.** Components use the six named scale keys (display, heading, subheading, body, small, caption) exclusively. Arbitrary rem values in component code are prohibited. The scale is normative.

**The Weight-Before-Size Rule.** Increase weight before increasing size. A 500→600 shift reads as hierarchy without changing the spatial rhythm. Reserve scale jumps for primary headings.

## 4. Elevation

The system is flat by default. Surfaces sit on the page background without shadows. Depth is communicated first through color: page (#f8fafc) → white card → bordered container. Shadows enter only when content is genuinely elevated above the canvas.

### Shadow Vocabulary

- **Subtle** (`0 1px 3px 0 rgb(15 23 42 / 0.06), 0 1px 2px -1px rgb(15 23 42 / 0.04)`): Cards, raised containers, the switch thumb. The minimum shadow — present, but invisible unless looked for.
- **Card** (`0 4px 24px -4px rgb(15 23 42 / 0.08), 0 1px 3px 0 rgb(15 23 42 / 0.04)`): Primary content blocks that need clear separation from the page. Reserved for focal surfaces.

### Named Rules

**The Flatness Rule.** Surfaces are flat at rest. A shadow is a response to elevation (floating panel, focused card, modal), never a default decoration. When in doubt, remove the shadow and use a border instead.

**The Buttons-Don't-Shadow Rule.** Interactive elements (buttons, inputs, chips) shift color on state change. They do not lift, glow, or shadow. Motion and shadow are reserved for structural elevation, not micro-interaction.

## 5. Components

### Buttons

Five variants, all sharing the same base geometry: 8px radius (md), 2.5rem default height, `small` font (0.875rem / 500 weight), 150ms color transitions.

- **Primary:** Clarity Green background, white text, 1rem horizontal padding. Shifts to clarity-green-hover on hover and active. No shadow. Disabled at 40% opacity with pointer-events blocked.
- **Outline:** White background, surface-200 border, surface-800 text. Border shifts to surface-300 and background to surface-50 on hover.
- **Ghost:** No background at rest, surface-700 text. Surface-50 background and surface-900 text on hover. Used for secondary navigation actions.
- **Brand Outline:** Transparent background, Clarity Green border and text. Fills with clarity-green-muted on hover. For secondary CTAs where green identity matters without primary weight.
- **Danger:** Red-600 background, white text, darkens to red-700 on hover. For destructive actions only.
- **Focus:** All variants share `ring-2 ring-brand ring-offset-1` on focus-visible. Keyboard accessibility is non-negotiable.
- **Sizes:** sm (2rem, caption text), md (2.5rem, small text), lg (2.75rem, body text), icon (2.25rem × 2.25rem, no text).

### Inputs & Fields

Bordered stroke inputs on white backgrounds — no filled or underlined variants.

- **Default:** White background, surface-200 border (1px), 8px radius, 0.625rem vertical / 0.75rem horizontal padding, body text / surface-900.
- **Placeholder:** Surface-300 — light enough to disappear when the field fills.
- **Focus:** Border shifts to Clarity Green, 1px ring in Clarity Green. No glow, no box-shadow. The ring replaces the border visually; it does not stack.
- **Error:** Red-200 border, red-50 background for error containers adjacent to fields.
- **Field Wrapper:** `.field` — flex-col, 6px gap between label and input, optional hint at caption size in surface-500.

### Switch / Toggle

Pill-shaped toggle (44×24px, rounded-full). The track shifts from surface-200 (off) to Clarity Green (on) via a 200ms color transition. A 16×16px white thumb with shadow-subtle slides 20px across the track. State is communicated by color alone — no label change required, but aria-checked is always current.

### Cards / Containers

- **Corner Style:** Large (12px, lg) for primary content cards; medium (8px, md) for inline elements.
- **Background:** White, always. Cards do not inherit surface-0 or surface-50 — white against the page background is the depth signal.
- **Border:** 1px surface-100 or surface-200 depending on context. Never border-radius + no border — cards must have at least one delineator.
- **Shadow:** Subtle shadow on raised cards; card shadow for primary focal blocks. Most cards use border + white background only.
- **Internal Padding:** 1.5rem–2rem for content cards; 1rem for compact containers.

### Wizard Step Indicator (Signature Component)

The onboarding wizard's progress indicator is the most distinctive component in the system. A horizontal ordered list; each node is a 32px circle with a 2px border, a step number or checkmark, and a label beneath.

- **Done:** Clarity Green filled circle, white checkmark (Lucide `Check`, 16px, 2.5 strokeWidth).
- **Active:** White circle, 2px Clarity Green border, Clarity Green step number. Label in Clarity Green at 500 weight.
- **Pending:** White circle, 2px surface-200 border, surface-400 number. Label in surface-400.
- **Connector:** 1px horizontal line between nodes. Done segments: Clarity Green. Pending: surface-200. Transitions at 300ms.
- **Counter:** Right-aligned caption in the header bar ("Passo 2 de 4") supplements the visual for narrow viewports.

### Navigation / Header

- **Top bar:** 64px height (py-4 + content), white background, 1px surface-100 bottom border. No shadow. Brand mark (32px square, Clarity Green fill, 8px radius, white Zap icon at 16px) + wordmark in small/semibold/surface-900/tracking-tight. Always present in app screens.
- **Wizard footer:** Matching white background, 1px surface-100 top border. Back (ghost text link, left-aligned) and Next/Submit (primary button, right-aligned). The footer reinforces the wizard's linear progress model — one step, one direction.

## 6. Do's and Don'ts

### Do:

- **Do** use Clarity Green exclusively on interactive and state elements: primary buttons, active wizard steps, on-state switches, focus rings, confirmed checkmarks. If it isn't an action or a confirmed state, it isn't green.
- **Do** use Inter's weight range (400–600) to establish hierarchy before reaching for size increases. A weight shift is less disruptive than a size jump.
- **Do** cap prose and form label copy at 65–75ch line length. Beyond that, comprehension drops for non-technical readers.
- **Do** let surface color steps do the layering work: page background → white card → bordered container. No shadow required for basic depth.
- **Do** use the six named scale keys (display, heading, subheading, body, small, caption) exclusively. The named scale is normative.
- **Do** apply negative letter-spacing to heading and display text. Tight tracking is part of the system's professional register.
- **Do** use `ring-2 ring-brand ring-offset-1` on all focus-visible states. Every interactive element must be keyboard-reachable with a visible ring.
- **Do** confirm every active/completed state with Clarity Green — active step circles, on-state switches, primary CTAs.

### Don't:

- **Don't** build cluttered widget layouts. One primary task per screen. Competing sections are cut before they ship, not styled around.
- **Don't** use WhatsApp's green (#25D366) or borrow the messaging app's visual grammar. Guardian's Clarity Green is distinct by design. The product is not a WhatsApp wrapper.
- **Don't** use dark mode surfaces as a default. The product serves business owners in daylight. Light-first is mandatory; a dark theme may come later as an explicit option, never as the first impression.
- **Don't** use consumer-app playfulness: bubbly shapes, emoji-heavy labels, celebration animations, illustrated empty states with cartoon characters.
- **Don't** use `border-left` (or `border-right`) greater than 1px as a colored accent stripe on cards, callouts, or list items. Use full borders, background tints, or leading icons.
- **Don't** use gradient text (`background-clip: text` with a gradient). Use a single solid color. Emphasis via weight or size.
- **Don't** apply shadow-card to ordinary UI elements. Shadows signal genuine elevation. If everything has a card shadow, nothing reads as elevated.
- **Don't** nest cards. A card inside a card is always the wrong answer — restructure the layout.
- **Don't** use Clarity Green for decorative purposes: section dividers, background washes, illustration accents. Decoration dilutes the signal value of the accent.
- **Don't** apply dark mode-by-default. If contrast needs increasing, increase it within the light palette first.
