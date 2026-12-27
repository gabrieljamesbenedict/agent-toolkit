# Developer Portfolio UI/UX & Styling Spec

> Precedence: User prompt overrides > `User Override Slots` > `Fallback Presets`.

## User Override Slots
Read from the user's prompt first. If omitted, pick **one** option from `Fallback Presets` and state it before coding.
- **STACK:** `vanilla HTML/CSS` | `Astro` | `Next.js + Tailwind` | user-specified
- **LAYOUT_ARCHETYPE:** `editorial_column` | `sticky_rail` | `bento_asymmetric` | user-specified
- **PALETTE:** `paper_ink` | `warm_editorial` | `terminal_slate` | custom hex tokens
- **FONT_PAIR:** `technical` | `editorial` | `neo_grotesk` | custom pair

## Fallback Presets (when slots are unspecified)
- **Layouts:**
  - `editorial_column`: Single left-aligned column (`max-width: 740px`), generous whitespace, `1px` hairline dividers.
  - `sticky_rail`: 2-col desktop (`280px` sticky left rail for name/nav/links + scrolling right feed); 1-col `<900px`.
  - `bento_asymmetric`: 12-col grid (`max-width: 1080px`), lead project full-width, secondary projects 2-col, flat `1px` borders.
- **Palettes** (define in `:root` CSS variables; `>=7:1` body contrast):
  - `paper_ink`: bg `#FAFAFA`, ink `#0F172A`, muted `#475569`, hair `#E2E8F0`, accent `#1D4ED8`
  - `warm_editorial`: bg `#F8F7F4`, ink `#18181B`, muted `#52525B`, hair `#E4E4E7`, accent `#B45309`
  - `terminal_slate`: bg `#0B0F14`, ink `#F1F5F9`, muted `#94A3B8`, hair `#1E293B`, accent `#38BDF8`
- **Font Pairs** (max 2 faces + optional mono strictly for tags/meta):
  - `technical`: Space Grotesk (headings) + Plus Jakarta Sans (body) + JetBrains Mono (meta)
  - `editorial`: Instrument Serif 400 (headings) + DM Sans (body) + IBM Plex Mono (meta)
  - `neo_grotesk`: IBM Plex Sans (headings + body) + IBM Plex Mono (meta)
- **Default Stack:** Semantic static HTML + modern CSS (zero JS unless strictly required).

## Layout & Spacing
- Single scrolling page; no multi-page maze or hidden sub-menus.
- Left-align body copy, lists, and project blocks; never center multi-line paragraphs.
- Vary section density; never stack identical 3-card grids back-to-back.
- Open-canvas styling (whitespace + `1px` hairlines) over shadowed cards or nested boxes.
- Mobile-first; zero horizontal overflow at `375–390px`; tap targets `>=44x44px`.

## Typography & Formatting
- 3-tier hierarchy: H1 display, H2 sections, `16–17px` body, `>=12–14px` meta/captions.
- Body line length `60–70ch`; line-height `1.55–1.7` (body), `1.08–1.25` (headings).
- Apply `text-wrap: pretty` on headings to avoid orphan words.
- Distinct link styling (color or `1px` underline) with visible `:hover` and `:focus-visible` states.
- Short scannable blocks (2–3 line paragraphs, concise bullets, plain text tags; no pill/badge spam).

## Visuals & Motion
- Cropped real screenshots, 30s GIFs, or clean diagrams; set explicit `width`/`height` to prevent CLS.
- 1 consistent SVG icon set (uniform stroke/size) paired with text labels; zero emojis as icons.
- Functional hover/focus transitions only (`<=200ms`); respect `prefers-reduced-motion`.

## Section Formatting
- **Nav:** Minimal top bar (or sticky left rail); name left, 3–4 anchor links + direct resume/contact right.
- **Hero:** Compact above-the-fold (`<=50–65%` viewport height); H1 + 1–2 line subhead + primary links; visible at `t=0ms`.
- **Projects:** Preview visual + title + compact metadata row (stack) + 2 distinct links (`Live Demo`, `Repo`).
- **Skills:** Categorized plain text or 2–3 col list; zero meters, percentages, or star ratings.
- **Footer:** Direct clickable links (Email, GitHub, LinkedIn, Resume PDF); avoid mandatory contact forms.

## Anti-Slop Ban List (Hard Fail)
- Purple/indigo/violet gradients, neon glows, or gradient text.
- Glassmorphism / `backdrop-filter` blur cards over busy backgrounds.
- Glowing avatar rings, typing-text hero animations, or scroll-triggered bounce-ins.
- Fake skill progress bars, circular gauges, or proficiency percentages.
- Centered hero + 3 identical icon-on-top feature cards.
- Stock photos, abstract 3D blobs, `particle.js`, fake dashboards, or custom cursors.
- Emoji UI icons or decorative monospace eyebrows (`01 // PROJECTS`).
- Heavy WebGL, scroll-jacking, or parallax gimmicks.
- Unstyled default Inter/Roboto or hardcoded hex colors outside `:root` tokens.

## Agent Execution & Self-Audit
1. **Lock tokens:** Resolve `User Override Slots` first; emit all colors, fonts, and spacing as `:root` CSS variables.
2. **Semantic code:** Use `<header>`, `<nav>`, `<main>`, `<section>`, `<footer>`, strict heading order (`H1->H2->H3`), and `alt` text on all images.
3. **Pre-output check:** Verify zero banned items, zero centered multi-line paragraphs, no overflow at `375px`, visible `:focus-visible` rings, `>=4.5:1` contrast (`>=7:1` body target), and zero unrequested JS libraries.
