---
name: excalidraw-deck
description: Turn a video idea plus supporting research into a multi-slide Excalidraw teaching deck where every slide is a real diagram plus a little text (never bullet lists), laid out as frameless 16:9 slides on one pannable canvas in the AI Automation Network brand. Use whenever the user gives an idea, notes, research, a transcript, a PDF, or a topic and wants an excalidraw deck, teaching deck, slide deck, or diagram slides to record a YouTube video against.
---

# Excalidraw Teaching Deck

Input: an idea + supporting information for a video. Output: a deck of **frameless slides** on one canvas, each slide a **title + short text + one real diagram**, in the brand's dark neon style. The creator pans/zooms slide-to-slide while recording.

This is the single umbrella skill — design methodology, brand palette, the layout toolkit, and the renderer all live in `references/` here. No API keys are required.

All commands below assume the skill is installed at `~/.claude/skills/excalidraw-deck/`. Every code block opens with `SKILL_DIR=~/.claude/skills/excalidraw-deck` so paths stay portable. Always use `python3`.

## Prerequisites

- **Python 3.11+** with Playwright — `pip install -r $SKILL_DIR/requirements.txt && python3 -m playwright install chromium`.
- **Node.js** (any modern LTS) to run deck-authoring build scripts — no npm install needed, `deck_builder.mjs` only uses the built-in `node:fs`.
- **Network access at render time** — the renderer runs Excalidraw's own `exportToSvg` in headless Chromium and pins `@excalidraw/excalidraw@0.18.0?bundle-deps` from esm.sh.

Generated decks are saved to the user's current working directory under `./workspace/<topic-slug>/` — they stay with the user's project, not inside the skill.

## Non-negotiable rules

- **No frames, no borders.** Never emit a `frame` element or a full-slide background rectangle. Slides are implied by position and spacing only.
- **Every slide is a diagram + text.** A slide that is only a title and bullet/paragraph text is wrong. Find the visual pattern for the idea (see `references/diagram-methodology.md` → Visual Pattern Library) and draw it. Aim for <30% of text elements inside containers; prefer free-floating text + lines + a few meaningful shapes.
- **A different pattern per slide.** Don't repeat the same pattern (timeline, funnel, tree, fan-out, ladder, assembly line, evidence panel, comparison...) on adjacent slides. Variety across the deck is the point.
- **Diagrams argue, not display.** The shape must carry the meaning. Use concrete evidence (real commands, real config, real names) over generic labels. Full methodology: `references/diagram-methodology.md`.
- **Length follows the research.** Slide count is driven by how much real content there is. Never pad; never invent facts. Every slide traces to the supplied information.
- **Brand.** Dark canvas `#0b0018`; colors/text hierarchy from `references/color-palette.md` (mirrored in `deck_builder.mjs` as `C`). Keep to ~3 strong colors per slide.

## Slide geometry

- Each slide is a **1920 × 1080** region, no drawn frame.
- Slides lay **left → right**, gap 240px: slide *i* origin is `x = i*(1920+240)`. `writeDeck()` handles this offset — author each slide in **local 0-based coords**.
- Consistent margins via the `head()` helper: kicker (`02 · TOPIC`, accent, ~22px) at (100,60), title (white, ~58px) at (100,95), one-line subtitle (lavender, ~26px) at (100,175). Diagram area below y≈270, within x 100–1820.
- Bookend with a title slide and a recap slide — each still carries a small motif diagram, not just text.

## The process (follow every time)

1. **Read the brand + methodology once.** `$SKILL_DIR/references/color-palette.md` and `$SKILL_DIR/references/diagram-methodology.md` (pattern library, container discipline, shape meaning, evidence artifacts, layout). `$SKILL_DIR/references/element-templates.md` and `$SKILL_DIR/references/json-schema.md` are the element format.
2. **Plan the slide list.** From the idea + research, write an ordered plan: for each slide — the one idea, the short text, and which visual pattern fits. Check pattern variety and that every slide is diagram-bearing. Confirm the plan with the user if the scope is ambiguous.
3. **Author with the toolkit.** Write a build script (in a scratch/working location) that imports `$SKILL_DIR/references/deck_builder.mjs` and defines one `slide(() => {...})` per slide using local 1920×1080 coords, then calls `writeDeck(outDir)`. Set every coordinate and color deliberately — the toolkit only removes JSON boilerplate, it does not lay out for you.
4. **Render + fix each slide on its own.** Render each `slide-NN.excalidraw` to PNG, **Read the PNG**, and fix against the methodology's vision + defect checks (no clipped text, arrows that don't cross shapes/text, balanced composition, correct pattern). Loop until each slide passes. Typically 1–3 passes.
5. **Assemble + final look.** `writeDeck()` already emits `deck-combined.excalidraw`; render it and confirm slides are evenly spaced, frameless, and consistent.

### Authoring template

```js
import { C, slide, head, text, ctext, rect, ellipse, diamond, label, line, arrow, dot, writeDeck }
  from '/Users/you/.claude/skills/excalidraw-deck/references/deck_builder.mjs';
// use the absolute path to $SKILL_DIR/references/deck_builder.mjs — the build script
// lives outside the skill directory, so a relative import path won't resolve.

slide(() => {                       // Slide 1 — title
  text(100,70,'BRAND KICKER',{size:22,color:C.accent});
  text(100,360,'Big Title',{size:92,color:C.white});
  // ...small motif diagram...
});
slide(() => {                       // Slide 2 — a concept as a diagram
  head('01 · TOPIC','Concept title','one-line subtitle');
  // ...draw the pattern that mirrors this concept...
});
// ...more slides...
writeDeck('./workspace/<topic-slug>');
```

Toolkit helpers: `head`, `text`, `ctext` (h-centered), `rect`, `ellipse`, `diamond`, `label` (bound centered text), `line`, `arrow` (optional `startEl`/`endEl` binding), `dot`. Palette in `C`.

## Rendering

```bash
SKILL_DIR=~/.claude/skills/excalidraw-deck
python3 "$SKILL_DIR/references/render_excalidraw.py" <file.excalidraw>
```

Outputs a PNG next to the file; then **Read** the PNG. Render individual slides while iterating; render `deck-combined.excalidraw` at the end.

First-time setup:
```bash
SKILL_DIR=~/.claude/skills/excalidraw-deck
pip install -r "$SKILL_DIR/requirements.txt"
python3 -m playwright install chromium
```

## Output

Under `./workspace/<topic-slug>/`:
- `deck-combined.excalidraw` — the full pannable deck (open in Excalidraw, pan left→right while recording).
- `slide-NN.excalidraw` + `slide-NN.png` per slide — for review and for cutting to individual frames.

## Customize the look

Edit `$SKILL_DIR/references/color-palette.md` and keep `C` in `$SKILL_DIR/references/deck_builder.mjs` in sync. Everything else is universal design methodology in `$SKILL_DIR/references/diagram-methodology.md`.
