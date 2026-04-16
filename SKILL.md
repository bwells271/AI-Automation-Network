---
name: ig-carousels
description: Creates high-converting Instagram carousels (6–10 slides) using competitive research, proven storytelling frameworks (PAS / Tutorial / Data-Driven), and HTML-to-PNG rendering at 1080×1350. Make sure to use this skill whenever the user wants to make, create, design, generate, or draft an Instagram carousel, asks for carousel slides, mentions IG slides or a multi-slide post, or provides a niche/topic and wants swipeable content — even if they don't explicitly say "carousel."
---

# Instagram Carousels Skill

Generates scroll-stopping Instagram carousels using competitive research, a proven storytelling framework (PAS / Tutorial / Data-Driven), and a Jinja2-HTML-to-PNG rendering pipeline (Playwright). Produces 1080×1350 slides in a numbered batch folder plus a preview grid, then iterates on user feedback.

All commands below assume the skill is installed at `~/.claude/skills/ig-carousels/`. Every code block opens with `SKILL_DIR=~/.claude/skills/ig-carousels` so paths stay portable. Always use `python3`.

## Prerequisites

- **Assets** (optional): Logos, product screenshots, or graphics in `$SKILL_DIR/assets/`. Logo reference sheets are auto-generated on first use.
- **Brand style**: `$SKILL_DIR/brand_style_guide.md` — colors, fonts, @handle, CTA voice. Drives every rendered slide via CSS variables.
- **API keys**: `GEMINI_API_KEY` and `SCRAPECREATORS_API_KEY` in `$SKILL_DIR/.env`.
- **Dependencies**: `pip install -r $SKILL_DIR/requirements.txt && python3 -m playwright install chromium`.

Generated carousels are saved to the user's current working directory under `./workspace/YYYY-MM-DD/<niche-slug>/` — they stay with the user's project, not inside the skill.

---

## Built-in Best Practices (enforced by this skill)

| Rule | Where it's enforced |
|---|---|
| Default 8 slides (sweet spot 8–10) | Step 1 prompt |
| Slide 1 = hook with specific benefit promise + information gap | `write_carousel_copy.py` prompt + `slide_hook` template |
| Hook must promise a specific payoff AND signal what's coming — topic names alone fail | `write_carousel_copy.py` prompt |
| One job per slide — no cramming | `write_carousel_copy.py` prompt + length caps |
| Hook ≤8 words, body headlines ≤6 words, body text ≤25 words, CTA ≤15 words | `write_carousel_copy.py` prompt |
| Framework = PAS, Tutorial, or Data-Driven | `propose_carousel_ideas.py` + template set |
| Tutorial congruity — every body slide uses `slide_tutorial_step` with sequential step numbers; no lone "Step 4" on slide 5 | `write_carousel_copy.py` prompt |
| Consistent brand system (colors, fonts, handle) across slides | `_base.html.j2` CSS variables |
| Swipe cue on body slides | `_base.html.j2` auto-renders when `swipe_cue: true` |
| CTA matched to funnel stage | Step 1 asks for CTA goal (Engagement/Saves/Leads/Sales) |
| 1080×1350 (4:5 portrait — IG's best-performing aspect ratio) | `render_slide.py` viewport |
| Gemini image generation for hook/CTA backgrounds (auto-called when no local asset found) | `generate_carousel.py` → `generate_asset.py` |
| `slide_command_cards` uses two-line ALL CAPS headline: `headline` (text color) + `headline_accent` (accent color) | `slide_command_cards.html.j2` |
| `slide_prompt_block` uses accent-colored border on code block + curved arrow | `slide_prompt_block.html.j2` |
| Light brand backgrounds auto-activate gradient headline + cream card overrides | `render_slide.py` `_is_light_color()` → `body.light-bg` |
| Muted brand color parsed from `brand_style_guide.md` and applied to `--c-muted` | `render_slide.py` `parse_brand_style()` |
| Footer text (handle + "save for later") auto-contrasts with background — dark bg → white, light bg → brand text color. No hardcoded colors. | `render_slide.py` `brand_tokens["footer_text"]` → `_base.html.j2` `--c-footer-text` |
| Icons always use `--slide-accent` so they pop against any background | `_base.html.j2` `.slide-icon-fa`, `.save-icon` |
| Overlay assets never at edges — positioned inline with the swipe hint row, right side, inset (`bottom: 390px; right: 90px`), never cropped | `_base.html.j2` `.overlay-wrap` CSS |
| Overlay assets keep original colors — scene integration via layered amber `drop-shadow` glow only; never sepia/hue-rotate/saturate | `_base.html.j2` `.overlay-img` CSS (`filter: drop-shadow`) |
| Overlay asset carried through ALL three hook variants (photo, clean, gradient) — never stripped | `generate_carousel.py` hook variant generation |
| @handle parsed after the colon in `brand_style_guide.md` — never matches the markdown label `@handle` | `render_slide.py` `parse_brand_style()` |

---

## The Exact Workflow — Follow Every Time

### Step 1 — INPUT: Gather Context

Ask these five questions in order. Do not proceed until all are answered.

1. **"What's your niche?"**
2. **"How many slides do you want? (Default 8 — the sweet spot is 8–10.)"**
3. **"What's your CTA goal? Pick one: Engagement, Saves, Leads, or Sales — or give me the exact CTA text."**
4. **"What's your Instagram @handle? (I'll stamp it on every slide + the CTA. Say 'skip' to leave the handle badge off entirely.)"**
5. **"Any logos you want in the carousel? Drop them in `$SKILL_DIR/assets/` and tell me which ones — or say no."**

Then check what's actually in the folders:

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
ls "$SKILL_DIR/assets/"
```

**Handle guard (critical):** Before rendering, inspect `brand_style_guide.md`. If the `@handle` line still contains `@your_handle` (or any placeholder), you MUST either (a) overwrite it with the user's real handle, or (b) delete the handle value entirely so it renders empty. Never ship a batch with a placeholder handle. `generate_carousel.py` will also fail loudly if it detects a placeholder — treat that error as a spec violation, not a retry condition.

Confirm niche, slide count, CTA goal, handle decision, and any named assets before proceeding.

---

### Step 1.5 — PALETTE: Auto-apply a niche-optimized palette

Colors are fully niche-driven — each niche gets its own accent color so carousels feel native to their content category. If the user provided a brand style guide with custom colors, validate those instead of applying a preset.

**If user provided brand colors** — skip `apply` and go straight to `validate`.

**Otherwise, auto-apply a niche preset:**

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/palette.py" apply --preset <preset-name> --brand-style "$SKILL_DIR/brand_style_guide.md"
```

Pick the best preset for the niche — no two niches should look the same:
- **Fitness / gym / sports / athletic** → `fitness-energy` (dark + electric green `#22C55E`)
- **Finance / investing / wealth / real estate** → `finance-emerald` (deep dark + emerald `#10B981`)
- **Wellness / yoga / meditation / mindfulness** → `wellness-sage` (warm cream + sage `#4D7C5F`)
- **Food / nutrition / cooking / recipes** → `food-warm` (cream + terracotta `#C2410C`)
- **Tech / dev / AI / engineering / data** → `tech-dark` (dark + electric cyan `#06B6D4`)
- **Business / coaching / entrepreneur / marketing** → `business-bold` (white + electric blue `#2563EB`)
- **Beauty / fashion / skincare / lifestyle** → `beauty-editorial` (warm black + gold `#D4A017`)
- **Entertainment / music / gaming / creator** → `creator-vivid` (deep navy + hot pink `#F472B6`)

When in doubt, match the dominant visual tone of top-performing accounts in that niche — not your personal preference.

Tell the user: "I've set the palette to `<preset-name>` for your `<niche>` niche — accent color is `<hex>`." Then validate it:

```bash
python3 "$SKILL_DIR/tools/palette.py" validate --brand-style "$SKILL_DIR/brand_style_guide.md"
```

If validation still shows FAIL issues after applying the preset (rare), show the report and ask the user to confirm before proceeding. If the user wants a custom palette, apply their colors first, then validate — flag any contrast failures with the specific risk ("your text-on-background contrast is 2.1:1 — slides will be unreadable") and get explicit confirmation before proceeding.

---

### Step 2 — Generate Logo Sheets for Any Specified Assets

For every logo the user wants, ensure a reference sheet exists (so image references reproduce correctly if used as inline graphics in future template variants).

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/generate_logo_sheet.py" "$SKILL_DIR/assets/<logo>.png"
```

If `{name}_sheet.png` already exists alongside the asset → it is reused automatically.

---

### Step 2.5 — CATALOG: Inventory user-provided assets (niche-filtered)

Before writing copy, have Gemini Vision inventory user-provided images in `$SKILL_DIR/assets/` so the copywriter can assign each relevant asset to the best-fitting slide. Always pass `--niche` so Gemini can filter out assets that don't belong in this carousel — for example, a developer tool mascot won't appear in a fitness carousel.

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/catalog_assets.py" --niche "<niche>"
```

This writes `$SKILL_DIR/assets/_catalog.json` containing only the assets Gemini judged relevant to the niche. Each entry includes `kind` (logo / screenshot / diagram / photo / icon), `subject`, and `best_slot` (brand_logo / content_image / graphic_image / background_image / overlay). Cached by mtime — re-runs only when assets change, or pass `--force` to re-classify.

If there are no user-provided assets (or none relevant to the niche), the catalog is written empty and the rest of the workflow proceeds normally (Gemini generates visuals).

Briefly summarize the catalog to the user — both what was included and what was skipped:
- "I see 2 relevant assets for your `<niche>` carousel: `myapp_logo.png` (brand logo → CTA), `dashboard_screenshot.png` (content image → analytics slide)."
- "I skipped `claude_code_crab.png` — it's a developer tool icon and wouldn't make sense in a fitness carousel."

This transparency builds trust and gives the user a chance to correct the filtering before rendering begins.

---

### Step 3 — RESEARCH: Top-performing carousels in this niche

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
NICHE_SLUG=$(echo "<niche>" | tr '[:upper:] ' '[:lower:]-' | tr -cd 'a-z0-9-')
DATE=$(date +%Y-%m-%d)
python3 "$SKILL_DIR/tools/search_ig_examples.py" "<niche>" \
  --output "workspace/$DATE/$NICHE_SLUG/refs/ig/"
```

This fetches up to 6 top Instagram carousels in the niche via ScrapeCreators, passes cover images + captions to Gemini Vision, and saves `analysis.txt` covering: hook patterns, copy voice, visual conventions, CTA patterns, framework signals, what's overused, and a contrarian stand-out strategy.

Read `analysis.txt`. Summarize the 2–3 most useful insights to the user.

---

### Step 4 — IDEATE: Propose 3–5 carousel concepts

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/propose_carousel_ideas.py" \
  --niche "<niche>" \
  --cta-goal "<engagement|saves|leads|sales or custom>" \
  --research "workspace/$DATE/$NICHE_SLUG/refs/ig/analysis.txt" \
  --num-ideas 4 \
  --output "workspace/$DATE/$NICHE_SLUG/ideas.json"
```

This returns JSON with 3–5 distinct concepts, each tagged with a framework (PAS / Tutorial / Data-Driven), a hook copy, body summary, and CTA copy.

Show the concepts to the user as a numbered list with their framework tag. Let them pick one — or ask for more ideas.

When the user picks, save the chosen concept to its own JSON file for the next step:

```bash
python3 -c "import json; ideas=json.load(open('workspace/$DATE/$NICHE_SLUG/ideas.json')); chosen=[c for c in ideas['concepts'] if c['label']=='<A|B|C|D>'][0]; json.dump(chosen, open('workspace/$DATE/$NICHE_SLUG/chosen.json','w'), indent=2)"
```

---

### Step 5 — OUTLINE: Write slide-by-slide copy

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/write_carousel_copy.py" \
  --concept-json "workspace/$DATE/$NICHE_SLUG/chosen.json" \
  --slides <N> \
  --research "workspace/$DATE/$NICHE_SLUG/refs/ig/analysis.txt" \
  --cta-goal "<engagement|saves|leads|sales>" \
  --brand-style "$SKILL_DIR/brand_style_guide.md" \
  --niche "<niche>" \
  --asset-catalog "$SKILL_DIR/assets/_catalog.json" \
  --output "workspace/$DATE/$NICHE_SLUG/batch-1/copy.json"
```

This writes a structured JSON: every slide gets `slide_num`, `role` (hook/body/cta), `template`, `headline`, optional `body`, optional `kicker`, accent color, and swipe-cue flag.

**Asset assignment** — when `--asset-catalog` is provided, the copywriter reviews every user asset and places each one on the best-fitting slide directly (sets `content_image` / `graphic_image` / `brand_logo` to the absolute file path). Slides that get a direct user asset skip Gemini image generation entirely. Slides without a matching user asset still get `content_image_prompt` / `graphic_prompt` fields so `generate_carousel.py` can fill them via Gemini.

Show the user the full outline (slide 1 hook → slide N CTA) as a compact list:

```
Slide 1 (hook) — "<headline>"
Slide 2 (body, PAS problem) — "<headline>" / <body>
...
Slide N (cta) — "<cta copy>"
```

Let the user approve or request copy tweaks before spending time on rendering. If they want changes, edit `copy.json` directly or re-run this step with a tighter instruction.

---

### Step 6 — GENERATE: Render all slides in parallel

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/generate_carousel.py" \
  --copy "workspace/$DATE/$NICHE_SLUG/batch-1/copy.json" \
  --brand-style "$SKILL_DIR/brand_style_guide.md" \
  --niche "<niche>" \
  --output "workspace/$DATE/$NICHE_SLUG/batch-1/"
```

Each slide is rendered by Playwright at exactly 1080×1350 and saved as `slide_01.png` … `slide_N.png`. The rendered HTML is also saved under `batch-1/prompts/` for debugging.

**Gemini image generation (automatic):** When rendering, `generate_carousel.py` auto-calls `generate_asset.py` to generate a dark cinematic background for the hook and CTA slides via Gemini (`gemini-2.0-flash-preview-image-generation` → falls back to `imagen-3.0-generate-002`). This requires `GEMINI_API_KEY` in `.env`. Generated images are cached in `$SKILL_DIR/assets/generated/` and reused across sessions. Pass `--niche` so the background prompt targets the right visual aesthetic. Skip with `--no-auto-assets` if you want a flat gradient instead.

---

### Step 7 — PREVIEW: Build the grid

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
BATCH="workspace/$DATE/$NICHE_SLUG/batch-1"
python3 "$SKILL_DIR/tools/combine_carousel_preview.py" \
  --inputs $BATCH/slide_*.png \
  --output "$BATCH/preview.png"
```

---

### Step 7.5 — HOOK VARIANTS: Pick your first slide

Every render automatically produces three hook options. Show the user `hook_comparison.png` first — it's the most important decision:

```bash
BATCH="workspace/$DATE/$NICHE_SLUG/batch-1"
# hook_comparison.png is auto-generated alongside the slides
```

```
Hook options in batch-1/:
  slide_01.png       ← With photo (cinematic background)
  hook_clean.png     ← Clean / type-only (pure brand palette)
  hook_gradient.png  ← Accent gradient (designed, no photo)
  hook_comparison.png ← Side-by-side comparison of all three
```

Ask the user: **"Which hook do you want to use?"** If they pick clean or gradient, copy it over slide_01.png before rebuilding the preview grid:

```bash
cp "$BATCH/hook_clean.png" "$BATCH/slide_01.png"
python3 "$SKILL_DIR/tools/combine_carousel_preview.py" \
  --inputs $BATCH/slide_*.png --output "$BATCH/preview.png"
```

The photo version works well when the background is dramatic and niche-relevant. The clean version often performs better on accounts with a strong brand identity. The gradient sits in between.

All three variants carry the overlay asset (mascot/logo) with identical positioning and glow treatment — only the background changes between them.

---

### Step 8 — REVIEW & ITERATE

Show the user `preview.png` and give them the menu of iteration options:

```
workspace/YYYY-MM-DD/<niche-slug>/batch-1/preview.png

Options:
  - Approve → you're done. Post-ready PNGs are in batch-1/
  - "Redo slide 4" → I'll rewrite slide 4's copy and re-render just that slide
  - "Change the CTA to Sales" → I'll rewrite slide N with a new CTA style
  - "Punchier copy on slide 3" → copy tweak + re-render
  - "Try a different framework" → I'll regenerate with PAS/Tutorial/Data-Driven
  - "More concept ideas" → back to Step 4
```

**Re-render a single slide (no need to regenerate the whole carousel):**

Edit the target slide in `batch-1/copy.json` (or regenerate just one via `write_carousel_copy.py` with surgical guidance), then:

```bash
SKILL_DIR=~/.claude/skills/ig-carousels
python3 "$SKILL_DIR/tools/generate_carousel.py" \
  --copy "workspace/$DATE/$NICHE_SLUG/batch-2/copy.json" \
  --brand-style "$SKILL_DIR/brand_style_guide.md" \
  --niche "<niche>" \
  --only-slide 4 \
  --output "workspace/$DATE/$NICHE_SLUG/batch-2/"
```

Rebuild the preview grid from the fullest-available batch (combine unchanged slides from batch-1 with the one new slide from batch-2).

**Full re-render** (e.g. different framework): restart at Step 5, output to `batch-2/`.

Keep iterating until the user is happy.

---

## How the Pipeline Works Internally

1. **Research (Gemini Vision)** — `search_ig_examples.py` hands real carousel cover images + captions to `gemini-2.5-flash` and extracts niche patterns.
2. **Ideation (Gemini Flash)** — `propose_carousel_ideas.py` prompts Gemini with the research + niche + CTA goal and enforces hook/framework rules via a strict JSON schema.
3. **Copywriting (Gemini Flash)** — `write_carousel_copy.py` generates slide-by-slide copy with length caps and template selection.
4. **Image generation (Gemini Imagen)** — `generate_carousel.py` auto-calls `generate_asset.py` before rendering. The hook slide gets a dark cinematic background generated via `gemini-2.5-flash-image` (falls back to `imagen-4.0-generate-001`, then a CSS gradient). Only the hook slide gets the background + overlay — never the CTA. Generated images are cached in `assets/generated/` by prompt hash and reused across sessions.
5. **Rendering (Playwright)** — `render_slide.py` loads a Jinja2 template, injects brand tokens (colors, fonts, @handle) parsed from `brand_style_guide.md`, and screenshots at 1080×1350. Body slides are pure HTML/CSS — no image generation needed.

---

## Templates

The skill ships with these templates in `$SKILL_DIR/templates/`:

### Visual-first templates

| Template | Role | Key data fields |
|---|---|---|
| `slide_command_cards` | Command pill + two-line ALL CAPS headline + 3-card layout — dev/tech niches. Modeled on @liambuilds.ai. | `command`, `headline` (ALL CAPS, ≤5 words), `headline_accent` (second line in accent color), `bullets: [{title, body}]`, `tags` |
| `slide_prompt_block` | "Send Claude this message" cursive label + accent-bordered terminal code block — @itstylergermain style | `headline`, `prompt_lines: [str]` (use `<mark>` for accent, `<span class="code-alt">` for secondary), `tags` |
| `slide_flow_diagram` | Compact process flow (boxes + arrows) — any niche | `headline`, `steps: [{label, title, highlighted}]`, `body`, `icon_fa` |
| `slide_data_stat` | Big stat number + context — any niche | `stat_value`, `stat_context`, `headline`, `icon_fa` |
| `slide_icon_grid` | Icon pill row or stacked list of tools/apps/items — any niche. Two modes: `pill_row` (compact icon bar, great for hook overview) or `list` (icon + name + description, great for "N tools" body slides). Auto-selects based on whether `items[].body` is present. | `headline`, `items: [{icon_fa, name, body}]`, `layout: "pill_row"\|"list"` |
| `slide_device_mockup` | Screenshot inside a rounded browser/device frame — shows software, websites, dashboards. Modeled on Tech Ex 1 (@shreya.bajaj style). | `headline`, `screenshot` (absolute path), `url_bar`, `step_number`, `icon_fa`, `body` |
| `slide_hub_spoke` | Full-slide radial hub-spoke diagram. THE most visually striking pure-CSS template. Glowing accent center circle + 4–8 satellite nodes with connecting lines. Modeled on @aifolks.org "Types of RAG" and "Use Cases" slides. | `headline`, `center` (center label), `nodes: [{label, icon_fa}]` (4–8 items), `center_sub` |
| `slide_two_column` | Two-column comparison grid — pros/cons, before/after, option A vs B. Two equal columns each with title + 3 text items. Modeled on @aifolks.org "Pros/Cons" slide. | `headline`, `col_a: {title, items[]}`, `col_b: {title, items[]}`, `col_a_accent`, `col_b_accent` |

### Copy-led templates

| Template | Role |
|---|---|
| `slide_hook` | Slide 1 — big serif headline, background image auto-injected |
| `slide_body` | Generic body — prose OR 3-card bullets (`bullets: [{title, body}]`) + `icon_fa` |
| `slide_pas_problem` | PAS: pain-point framing — supports `bullets` + `icon_fa` |
| `slide_pas_agitate` | PAS: cost/consequence, accent left-bar — supports `bullets` + `icon_fa` |
| `slide_pas_solve` | PAS: solution reveal in tinted card — supports `bullets` + `icon_fa` |
| `slide_tutorial_step` | Numbered step with large step badge |
| `slide_quote` | Pull-quote / callout |
| `slide_cta` | Final slide — editorial open layout (see CTA section below) |

### Visual-first rule (every carousel, every niche)

At least **2 body slides** must use a visual template. Choose by niche:

- **Dev / tech / Claude Code** → `slide_command_cards` (with `headline_accent`), `slide_prompt_block`, `slide_flow_diagram`, `slide_hub_spoke`, `slide_icon_grid`, `slide_device_mockup`
- **Business / coaching / solopreneur** → `slide_hub_spoke`, `slide_two_column`, `slide_data_stat`, `slide_flow_diagram`, `slide_icon_grid` (tools list), `slide_body` with `bullets` + `icon_fa`
- **Lifestyle / wellness / food / fitness** → `slide_hub_spoke`, `slide_data_stat`, `slide_flow_diagram`, `slide_icon_grid`, `slide_body` with `bullets` + `icon_fa`
- **SaaS / software / product** → `slide_device_mockup`, `slide_hub_spoke`, `slide_two_column`, `slide_icon_grid`, `slide_command_cards`, `slide_flow_diagram`

No more than **2 consecutive** plain `slide_body` prose slides — break them up with a stat, flow, hub-spoke, two-column, or icon grid.

### Gemini visual generation — three types, three roles

| Type | When to use | Set this field |
|---|---|---|
| `graphic_prompt` | Slides with data, numbers, percentages, processes — renders as a compact SVG chart card inside the slide | `graphic_prompt: "bar chart: focus +30%, memory +22%..."` |
| `illustration_prompt` | Non-dev body slides with a strong concept metaphor — renders as a centered 3D-style illustration in the lower half | `illustration_prompt: "pricing strategy"` |
| `content_image_prompt` | Food / real estate / fitness — photorealistic full-height photo | `content_image_prompt: "cinematic overhead flat lay..."` |

**Decision tree — which visual to use:**
- Real data/numbers/comparisons → `graphic_prompt` (bar chart, donut, stat grid, timeline)
- Process as a visual → `graphic_prompt` (timeline or step list) OR `slide_flow_diagram` template
- Types / categories / ecosystem map → `slide_hub_spoke` (pure CSS — no Gemini needed)
- Comparison / pros-cons → `slide_two_column` (pure CSS — no Gemini needed)
- Concept with visual metaphor, non-dev niche → `illustration_prompt`
- Food / real estate / fitness → `content_image_prompt`
- Tools / apps / items list → `slide_icon_grid`

### Light / cream palette niches

When the brand background is a light color (cream, white, off-white), the skill auto-applies:
- **Gradient headline** on the hook slide (accent color → dark, matching @alex.snippet style) — no config needed
- **Lighter card backgrounds** so content cards pop on the bright bg
- **`ornament: true`** on the hook slide adds decorative asterisk corner ornaments (set this in copy.json for the hook slide)

### `icon_fa` — Font Awesome icons (required on all body slides)

Every body slide must have an `icon_fa` field — a Font Awesome 6 Free class string that renders as a 96px accent-colored icon above the headline. This is the visual anchor for the slide.

```json
"icon_fa": "fa-solid fa-chart-line"
```

Font Awesome 6 Free is loaded via CDN in `_base.html.j2`. Choose a different icon per slide — no repeats in one carousel. Common choices by niche:

| Niche | Icons |
|---|---|
| Nutrition / food | `fa-solid fa-dumbbell` `fa-solid fa-heart-pulse` `fa-solid fa-seedling` `fa-solid fa-fire-flame-curved` `fa-solid fa-egg` `fa-solid fa-fish` |
| Business / coaching | `fa-solid fa-chart-line` `fa-solid fa-bullseye` `fa-solid fa-trophy` `fa-solid fa-money-bill-trend-up` `fa-solid fa-rocket` `fa-solid fa-key` `fa-solid fa-gears` |
| Dev / tech | `fa-solid fa-terminal` `fa-solid fa-code` `fa-solid fa-bolt` `fa-solid fa-robot` `fa-solid fa-bug` `fa-solid fa-shield-halved` |
| Finance | `fa-solid fa-chart-pie` `fa-solid fa-piggy-bank` `fa-solid fa-arrow-trend-up` `fa-solid fa-lock` |
| General | `fa-solid fa-circle-check` `fa-solid fa-star` `fa-solid fa-lightbulb` `fa-solid fa-triangle-exclamation` |

### `slide_cta` — Editorial open layout

The CTA slide uses an open editorial layout — no box. Three stacked elements:

1. **`headline`** — value statement at the top in large serif (`≤12 words`), e.g. "Save this for your next Claude session."
2. **`body`** — CTA instruction in Caveat script, e.g. "Comment below:" or "Download free guide:"
3. **`giant_word`** — the action keyword displayed huge in accent color with a hand-drawn wavy underline and a curved arrow pointing directly at it from above, e.g. `"SAVE"` / `"FOODS"` / `"GUIDE"` / `"UNLOCK"`

Always set all three fields. The arrow is auto-rendered — no extra config needed.

CTA goal → keyword mapping:
| Goal | `giant_word` | `headline` pattern |
|---|---|---|
| **Saves** | `"SAVE"` | "Save this before your next [task]." |
| **Engagement** | the comment word, e.g. `"FOODS"` | "Want the full breakdown?" |
| **Leads** | `"GUIDE"` or `"FREE"` | "Download the free guide." |
| **Sales** | `"SHOP"` or `"LINK"` | "Tap the link in bio." |

### `_base.html.j2` features (auto-rendered on every slide)

- **Slide counter** — `N / TOTAL` top-right
- **Social footer** — gradient Instagram logo + handle (left), accent-colored filled bookmark + "save for later" (right). Always present, always clean — nothing else goes in the footer area.
- **Footer accent bar** — 12px brand accent bar at the very bottom
- **Font Awesome 6 Free** — loaded via CDN for `icon_fa` rendering
- **Swipe cue** — bottom arrow when `swipe_cue: true`
- **Watermark text** — ghosted large background text when `watermark: "text"` is set
- **Photo contrast override** — when a background image is present (`.has-bg`), all text is forced white with a gradient dark overlay for guaranteed readability regardless of image brightness
- **Texture overlay** — diagonal accent gradient + edge grid on every slide via `.slide-texture`
- **JetBrains Mono** — for code blocks and monospace elements

Brand colors come from `brand_style_guide.md` — no need to touch templates for color changes.

### Niche-aware background and overlay injection

`generate_carousel.py` auto-injects a background image on the hook slide:
- Generates a **niche-specific** background via Gemini Imagen (cached by niche slug in `assets/generated/`)
- **Dev/tech/Claude Code niches** additionally get the character overlay (crab mascot)
- **All other niches** get only the background — no mascot injection
- Pass `--no-auto-assets` to skip entirely and use a flat CSS gradient instead

Background prompts are niche-aware: dark cinematic for dev/tech, warm natural light for wellness/food, clean bright for coaching/business. See `generate_asset.py` for the full prompt library.

**Overlay asset treatment (enforced in `_base.html.j2`):**
- **Placement** — `.overlay-wrap` sits `bottom: 390px; right: 90px`, vertically inline with the swipe hint row. Never at the edge, never over the headline.
- **Size** — `width: 190px`. Small enough to be secondary to the headline, present enough to brand the slide.
- **Scene integration** — `filter: drop-shadow` with two layered amber glows (`rgba(217,119,6,0.75)` tight, `rgba(217,119,6,0.35)` wide) + a grounding black shadow. Original asset colors are never altered (no sepia, no hue-rotate, no saturate).
- **Rotation** — `rotate(-6deg) perspective(700px) rotateY(-5deg)` for a placed-not-pasted feel.
- **All three hook variants** — photo, clean, gradient — carry the overlay. Only the background differs between them. Never pop `overlay_image` when building variants.

### Texture overlay (must-have — never remove)

Every slide automatically receives a two-layer texture via `.slide-texture`:

1. **Diagonal accent gradient** — `var(--slide-accent)` at 14% bleeds in from the top-left corner, fades to transparent at ~40%, then `var(--c-primary)` deepens the bottom-right. Adds depth to flat solid-colour slides.

2. **Rectangular edge grid** — CSS repeating grid lines at `60px` spacing visible only at the 4 edges, invisible in the content safe zone. Photo-backed slides use 5% opacity.

**Do not rebuild `_base.html.j2` without re-adding this layer.** Slides without it look flat and AI-generated.

---

## CTA Goal → CTA Style Mapping

| Goal | `giant_word` | `body` line | `headline` |
|---|---|---|---|
| **Engagement** | The comment word, e.g. `"FOODS"` | "Comment below:" | "Want the full [X] breakdown?" |
| **Saves** | `"SAVE"` | "Save this post:" | "Save this before your next [session/launch/workout]." |
| **Leads** | `"GUIDE"` or `"FREE"` | "Download free guide:" or "Link in bio →" | "Get the full [X] — it's free." |
| **Sales** | `"SHOP"` or `"LINK"` | "Tap the link in bio:" | "Ready to [outcome]?" |

`propose_carousel_ideas.py` uses these as guidance when writing CTA copy for each concept.

---

## API Keys (.env)

| Key | Used by |
|---|---|
| `GEMINI_API_KEY` | Vision analysis, ideation, copywriting |
| `SCRAPECREATORS_API_KEY` | `search_ig_examples.py` — Instagram search |

---

## Output Layout

```
<user's cwd>/
└── workspace/
    └── YYYY-MM-DD/
        └── <niche-slug>/
            ├── refs/ig/
            │   ├── analysis.txt        ← niche research
            │   ├── posts.json          ← raw post metadata
            │   └── ig_post_*.jpg       ← competitor carousel covers
            ├── ideas.json              ← all proposed concepts
            ├── chosen.json             ← the concept the user picked
            ├── batch-1/
            │   ├── copy.json           ← slide-by-slide copy
            │   ├── slide_01.png … slide_N.png
            │   ├── preview.png         ← N-up grid (main deliverable)
            │   └── prompts/            ← rendered HTML (debug)
            ├── batch-2/
            └── batch-3/ ...
```

---

## Continuing After the First Batch

- **Same niche, same concept, swap a slide** — edit `copy.json` in the latest batch (or regenerate it), then run `generate_carousel.py --only-slide N`. Rebuild the preview grid.
- **Same niche, new concept** — re-pick from `ideas.json`, jump to Step 5 with the new chosen concept, output to a new batch folder.
- **New niche entirely** — start from Step 1 with fresh research.

Prompt quality drives output quality. The research in `analysis.txt` exists so every concept and copy iteration stays grounded — re-feed it on every step, not just the first.
