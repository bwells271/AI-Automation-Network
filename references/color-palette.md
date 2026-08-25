# Color Palette & Brand Style — AI Automation Network

**This is the single source of truth for all colors and brand-specific styles.** To customize diagrams for another brand, edit this file — everything else in the skill is universal.

**Brand:** AI Automation Network (Brennan Wells). Dark neon-purple aesthetic. Canvas is deep purple, not white. The visual vocabulary is mostly light free-floating text on the dark canvas, with a small number of saturated brand-colored shapes as heroes. Keep it clean (`roughness: 0`), high-contrast, and restrained — brand guideline is "no more than ~3 strong colors per view."

---

## Canvas / Background

| Property | Value |
|----------|-------|
| Canvas background (`appState.viewBackgroundColor`) | `#0b0018` |
| Deeper panel / evidence background | `#1A0E26` |

**Every `.excalidraw` file MUST set `appState.viewBackgroundColor` to `#0b0018`.** The whole palette below is tuned for that dark canvas — light fills would wash out.

---

## Shape Colors (Semantic)

Colors encode meaning, not decoration. On the dark canvas each fill is saturated enough to sit forward of `#0b0018`, paired with a **lighter** stroke (inverted from a light-canvas palette) and white text. Use shapes sparingly — most concepts are free-floating text (see container rules in SKILL.md).

| Semantic Purpose | Fill | Stroke | Text on it |
|------------------|------|--------|------------|
| Primary / Hero / Key action | `#FF2FB3` | `#FF8AD4` | `#FFFFFF` |
| Secondary | `#B010B8` | `#DD72E2` | `#FFFFFF` |
| Tertiary / Neutral panel | `#3A2154` | `#8B6BA8` | `#FFFFFF` |
| Start / Trigger / Input | `#6D28D9` | `#B79CF0` | `#FFFFFF` |
| End / Success / Output | `#0E7C6B` | `#4FD1B5` | `#FFFFFF` |
| Decision | `#B45309` | `#F0B064` | `#FFFFFF` |
| AI / LLM / Claude | `#7C2FB0` | `#DD72E2` | `#FFFFFF` |
| Inactive / Disabled | `#3A2154` | `#6B5A80` (use dashed stroke) | `#B8A0C4` |
| Error | `#B91C1C` | `#F08A8A` | `#FFFFFF` |

**Rule (dark canvas):** saturated/mid fill + lighter stroke + white text. Never a near-white fill (it flattens against nothing and blinds on dark).

---

## Text Colors (Hierarchy)

Free-floating text is the primary vocabulary here. Use color + size for hierarchy instead of boxes.

| Level | Color | Use For |
|-------|-------|---------|
| Title | `#FFFFFF` | Section headings, major labels, the diagram title |
| Subtitle | `#DD72E2` | Subheadings, secondary labels, kickers |
| Body / Detail | `#B8A0C4` | Descriptions, annotations, metadata (muted lavender) |
| Accent highlight | `#FF2FB3` | A single emphasized word/number worth pulling the eye to |
| On light/brand fills | `#FFFFFF` | Text inside any semantic shape above |
| On dark evidence bg | see below | Text inside code/JSON panels |

---

## Evidence Artifact Colors

Code snippets, JSON payloads, real data. These sit naturally on the dark brand — use the deeper panel background so they read as "inset."

| Artifact | Background | Stroke | Text Color |
|----------|-----------|--------|------------|
| Code snippet | `#1A0E26` | `#4A2E63` | Base `#E6D8F0`; keywords `#FF2FB3`; strings `#4FD1B5`; comments `#7A6690` |
| JSON / data example | `#1A0E26` | `#4A2E63` | Keys `#DD72E2`; values/strings `#4FD1B5`; punctuation `#B8A0C4` |

---

## Default Stroke & Line Colors

| Element | Color |
|---------|-------|
| Arrows | Use the **stroke** color of the source element's semantic purpose (lighter brand tone) |
| Neutral arrows / connectors | `#DD72E2` |
| Structural lines (dividers, trees, timelines) | `#8B6BA8` (muted) or `#DD72E2` (emphasis) |
| Marker dots (fill + stroke) | `#FF2FB3` |

---

## Font

- `fontFamily: 3` (monospace) — on-brand for an AI-automation / developer audience. Keep it consistent across all text.

---

## Do Not

- Do not use a white or near-white canvas — the brand canvas is `#0b0018`.
- Do not invent new hues outside this file. If a concept doesn't map to a semantic category, use Tertiary/Neutral or Secondary.
- Do not use more than ~3 strong colors in a single diagram view. Lean on the text-hierarchy grays/lavenders + one or two brand accents.
- Do not use light fills with dark strokes (that's a light-canvas pattern; here it's inverted).
