---
name: Aerospace Reliability Interface
colors:
  surface: '#10131a'
  surface-dim: '#10131a'
  surface-bright: '#363940'
  surface-container-lowest: '#0b0e14'
  surface-container-low: '#191c22'
  surface-container: '#1d2026'
  surface-container-high: '#272a31'
  surface-container-highest: '#32353c'
  on-surface: '#e1e2eb'
  on-surface-variant: '#c2c6d6'
  inverse-surface: '#e1e2eb'
  inverse-on-surface: '#2e3037'
  outline: '#8c909f'
  outline-variant: '#424754'
  surface-tint: '#adc6ff'
  primary: '#adc6ff'
  on-primary: '#002e6a'
  primary-container: '#4d8eff'
  on-primary-container: '#00285d'
  inverse-primary: '#005ac2'
  secondary: '#4edea3'
  on-secondary: '#003824'
  secondary-container: '#00a572'
  on-secondary-container: '#00311f'
  tertiary: '#ffb95f'
  on-tertiary: '#472a00'
  tertiary-container: '#ca8100'
  on-tertiary-container: '#3e2400'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#d8e2ff'
  primary-fixed-dim: '#adc6ff'
  on-primary-fixed: '#001a42'
  on-primary-fixed-variant: '#004395'
  secondary-fixed: '#6ffbbe'
  secondary-fixed-dim: '#4edea3'
  on-secondary-fixed: '#002113'
  on-secondary-fixed-variant: '#005236'
  tertiary-fixed: '#ffddb8'
  tertiary-fixed-dim: '#ffb95f'
  on-tertiary-fixed: '#2a1700'
  on-tertiary-fixed-variant: '#653e00'
  background: '#10131a'
  on-background: '#e1e2eb'
  surface-variant: '#32353c'
typography:
  headline-lg:
    fontFamily: Geist
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  headline-sm:
    fontFamily: Geist
    fontSize: 18px
    fontWeight: '500'
    lineHeight: 24px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  data-lg:
    fontFamily: JetBrains Mono
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  data-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
  data-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-caps:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '700'
    lineHeight: 16px
    letterSpacing: 0.05em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  unit: 4px
  gutter: 24px
  margin-page: 32px
  card-padding: 20px
  sidebar-width: 260px
---

## Brand & Style

This design system is built for mission-critical aerospace environments. The aesthetic is "Technical Industrial," blending high-density information with high-stakes clarity. It evokes the feeling of a modern mission control center—focused, authoritative, and precise.

The style leverages **Minimalism** with **Glassmorphic** accents. It prioritizes data integrity by using dark, low-fatigue backgrounds that allow status-driven accent colors to stand out instantly. Visual hierarchy is established through structural grid alignment and subtle luminous effects rather than traditional skeuomorphism.

**Core Principles:**
- **Zero Distraction:** Every pixel must serve a functional purpose in component analysis.
- **Luminous Priority:** Use light and color only to signal status or draw attention to critical failures.
- **Technical Density:** Support high information density without sacrificing legibility.

## Colors

The palette is strictly functional, optimized for low-light control room environments.

- **Backgrounds:** The primary canvas uses `#0B0E14` (Charcoal), with `#111827` (Deep Navy) reserved for cards and elevated surfaces to create depth.
- **Status Accents:**
    - **Pass/Safe:** Emerald (#10B981) for components meeting all reliability benchmarks.
    - **Review/Warning:** Amber (#F59E0B) for components nearing thermal or vibration limits.
    - **Reject/Critical:** Rose (#F43F5E) for immediate failures or high-risk anomalies.
    - **Info/Telemetry:** Electric Blue (#3B82F6) for active selections and predicted data paths.
- **Borders:** Use a desaturated blue-grey (#1F2937) to define structure without adding visual noise.

## Typography

This design system uses a dual-font strategy to separate UI navigation from technical data.

- **Geist/Inter (UI & Narrative):** Used for headers, descriptions, and navigational elements. It provides a clean, modern frame for the data.
- **JetBrains Mono (Technical Readouts):** Mandated for all numerical values, timestamps, serial numbers, and coordinate data. The monospaced nature ensures that fluctuating numbers do not cause layout shifts and remain legible during rapid scanning.

**Scaling for Mobile:**
On devices smaller than 768px, `headline-lg` should scale down to 24px (headline-md equivalent) to maintain readability within condensed viewport widths.

## Layout & Spacing

The layout follows a **Fixed Grid** philosophy for the main dashboard containers to ensure instrumentation stays in predictable locations, while content cards within the grid utilize fluid behavior.

- **Sidebar:** A persistent 260px left-hand navigation allows for quick switching between component categories.
- **Grid:** A 12-column system on desktop, collapsing to 1 column on mobile.
- **Rhythm:** An 8px base unit drives all spacing. For tight technical readouts, a 4px "sub-grid" is permitted.
- **Breakpoints:**
    - Mobile: < 640px (Margins: 16px)
    - Tablet: 640px - 1024px (Margins: 24px)
    - Desktop: > 1024px (Margins: 32px)

## Elevation & Depth

In a mission control context, traditional drop shadows are replaced with **Luminous Tiers** and **Tonal Layering**.

- **Surface Tiers:** The background is `#0B0E14`. Cards and secondary panels sit on `#111827`. 
- **Borders over Shadows:** Depth is primarily communicated through 1px solid borders. For active or critical elements, use a "Luminous Glow"—a subtle outer box-shadow with a 4px blur, using the status color at 20% opacity.
- **Backdrop Blur:** Modals and fly-out menus should use a 12px backdrop blur with a semi-transparent (#111827 at 80%) fill to maintain context of the underlying data.

## Shapes

The shape language is "Soft-Industrial." Avoid organic pill shapes or aggressive rounding.

- **Standard Elements:** Use a 4px radius (`rounded-sm`) for buttons, inputs, and small chips.
- **Containers:** Use an 8px radius (`rounded-lg`) for main dashboard cards and modals.
- **Data Points:** Status indicators (LED style) are perfectly circular to differentiate them from interactive UI elements.

## Components

- **Buttons:** Primary buttons use a solid Electric Blue fill with white text. Secondary buttons are ghost-style with a 1px border. "Destructive" or "Reject" buttons use a Rose border that glows on hover.
- **Status Chips:** Small, rectangular badges with a subtle background tint (10% opacity) and high-contrast text of the same status color.
- **Data Cards:** Cards must have a header area using `label-caps` for the title. Technical data inside cards should be aligned to a sub-grid using `JetBrains Mono`.
- **Input Fields:** Dark background (#0B0E14) with a 1px border. The border should turn Electric Blue on focus with a subtle glow.
- **Lists:** Use "Zebra-striping" with alternate rows slightly lighter (#151B28) to help the eye track across wide technical tables.
- **Reliability Gauges:** Circular or linear progress bars. The fill color must dynamically change based on the value: 0-70% (Rose), 71-90% (Amber), 91-100% (Emerald).
- **Telemetry Charts:** Sparklines should be Electric Blue by default, turning Rose if they cross a critical reliability threshold.