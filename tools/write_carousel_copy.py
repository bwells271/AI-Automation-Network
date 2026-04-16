#!/usr/bin/env python3
"""
Write slide-by-slide copy for a chosen carousel concept.

Outputs a structured JSON that generate_carousel.py feeds into Jinja2 templates
and Playwright. Enforces carousel best practices: one job per slide, hook carries
80% of the weight, consistent brand system, CTA matched to funnel goal.

Usage:
    python tools/write_carousel_copy.py \
        --concept-json workspace/YYYY-MM-DD/<slug>/chosen_concept.json \
        --slides 8 \
        --research workspace/YYYY-MM-DD/<slug>/refs/ig/analysis.txt \
        --cta-goal engagement \
        --brand-style brand_style_guide.md \
        --output workspace/YYYY-MM-DD/<slug>/batch-1/copy.json
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).parent.parent / ".env")

# Allowed templates per framework — all frameworks now include data_stat and flow_diagram
# so the writer can break up PAS slides with a stat or diagram for visual variety
FRAMEWORK_TEMPLATES = {
    "PAS": ["slide_hook", "slide_pas_problem", "slide_pas_agitate", "slide_pas_solve",
            "slide_body", "slide_data_stat", "slide_flow_diagram", "slide_hub_spoke",
            "slide_two_column", "slide_icon_grid", "slide_device_mockup", "slide_quote", "slide_cta"],
    "Tutorial": ["slide_hook", "slide_tutorial_step", "slide_body", "slide_data_stat",
                 "slide_command_cards", "slide_prompt_block", "slide_flow_diagram",
                 "slide_hub_spoke", "slide_two_column", "slide_icon_grid",
                 "slide_device_mockup", "slide_quote", "slide_cta"],
    "Data-Driven": ["slide_hook", "slide_data_stat", "slide_body", "slide_command_cards",
                    "slide_prompt_block", "slide_flow_diagram", "slide_hub_spoke",
                    "slide_two_column", "slide_icon_grid", "slide_device_mockup",
                    "slide_quote", "slide_cta"],
}

ALL_TEMPLATES = [
    "slide_hook",
    "slide_pas_problem",
    "slide_pas_agitate",
    "slide_pas_solve",
    "slide_tutorial_step",
    "slide_data_stat",
    "slide_body",
    "slide_command_cards",
    "slide_prompt_block",
    "slide_flow_diagram",
    "slide_hub_spoke",
    "slide_two_column",
    "slide_icon_grid",
    "slide_device_mockup",
    "slide_quote",
    "slide_cta",
]

# Visual-first templates that must appear in every carousel (at least 2 of 6+ slides)
VISUAL_TEMPLATES = ["slide_command_cards", "slide_prompt_block", "slide_flow_diagram",
                    "slide_data_stat", "slide_hub_spoke", "slide_two_column",
                    "slide_icon_grid", "slide_device_mockup"]


VISUAL_NICHES = {
    "real estate", "property", "food", "nutrition", "fitness", "gym", "workout",
    "travel", "fashion", "style", "wellness", "cooking", "recipe", "nature",
    "photography", "interior design", "architecture", "landscape", "beauty",
    "skincare", "health", "yoga", "sports", "outdoor", "garden", "home decor",
}


def is_visual_niche(niche: str) -> bool:
    niche_lower = niche.lower()
    return any(kw in niche_lower for kw in VISUAL_NICHES)


def build_asset_block(catalog: dict) -> str:
    """Format the asset catalog as a prompt block the copywriter can reason over."""
    assets = (catalog or {}).get("assets", [])
    if not assets:
        return ""

    lines = [
        "",
        "USER-PROVIDED ASSETS (use these DIRECTLY — do not generate prompts for slides where a matching user asset exists):",
        "",
    ]
    for a in assets:
        lines.append(
            f"- file: {a.get('file','')}\n"
            f"  filename: {a.get('filename','')}\n"
            f"  kind: {a.get('kind','?')}\n"
            f"  subject: {a.get('subject','')}\n"
            f"  best_slot: {a.get('best_slot','?')}\n"
            f"  recommended_topic: {a.get('recommended_topic','')}\n"
        )
    lines.append(
        "HOW TO USE THESE ASSETS:\n"
        "- If an asset's best_slot is 'brand_logo' → set `brand_logo: <file>` on the slide_cta slide (and nowhere else).\n"
        "- If 'content_image' → on a body slide whose topic matches recommended_topic, set `content_image: <file>` DIRECTLY.\n"
        "  Do NOT also set `content_image_prompt` on that slide. Skip Gemini generation for this slide.\n"
        "- If 'graphic_image' → on a body slide with matching topic (process, data, comparison), set `graphic_image: <file>` directly.\n"
        "  Do NOT set `graphic_prompt` on that slide.\n"
        "- If 'background_image' → set `background_image: <file>` on the slide_hook slide (replaces auto-generated Gemini background).\n"
        "- If 'overlay' → set `overlay_image: <file>` on slide_hook.\n"
        "- Match assets to slide topics INTELLIGENTLY. A dashboard screenshot belongs on a slide about analytics/results, not a random body slide.\n"
        "- Every asset should appear on EXACTLY ONE slide when it fits — never repeat the same asset across slides.\n"
        "- If no slide topic naturally fits an asset, leave the asset unused rather than forcing it. Do NOT invent a slide to justify an asset.\n"
        "- Use `file` exactly as provided above (absolute path). The renderer will base64-embed it.\n"
    )
    return "\n".join(lines)


def build_prompt(
    concept: dict,
    slides: int,
    research: str,
    cta_goal: str,
    brand_style: str,
    handle: str,
    niche: str = "",
    asset_catalog: dict = None,
) -> str:
    framework = concept.get("framework", "PAS")
    templates = FRAMEWORK_TEMPLATES.get(framework, ALL_TEMPLATES)
    visual = is_visual_niche(niche)
    asset_block = build_asset_block(asset_catalog or {})
    content_image_note = (
        f'\n\n⚠️  VISUAL NICHE DETECTED: "{niche}". '
        "You MUST include visual content on at least 1–2 slides:\n"
        "- Use `graphic_prompt` on any slide with data/stats/processes (preferred — compact, informative).\n"
        "- Use `content_image_prompt` on 1 slide for a cinematic real-world photo (full-height, photographic).\n"
        "Omit `bullets` on those slides — use `icon_fa` + `body` + the visual field instead."
    ) if visual else (
        "\n\n📊 Use `graphic_prompt` on at least 1 slide that has data, stats, or a visualizable process. "
        "This renders a compact chart/diagram card alongside the text — more informative than bullet points."
    )

    return f"""You are writing the slide-by-slide copy for an Instagram carousel.{content_image_note}
{asset_block}
CONCEPT:
{json.dumps(concept, indent=2)}

TOTAL SLIDES: {slides}
FRAMEWORK: {framework}
CTA GOAL: {cta_goal}
CREATOR HANDLE: {handle or '(not provided)'}

NICHE RESEARCH (for tone, vocabulary, and stand-out angles):
---
{research.strip() or '(none provided)'}
---

BRAND STYLE:
---
{brand_style.strip() or '(none provided)'}
---

ABSOLUTE RULES:
- Slide 1 is the HOOK. Use the concept.hook_copy as the headline (or refine slightly if needed). ≤ 8 words.
  HOOK QUALITY BAR (critical): The hook MUST do two things: (1) promise a specific, tangible outcome the viewer will gain by swiping — not just name a topic, and (2) create an information gap that makes NOT swiping feel like a loss. "Build 10x Faster with Claude Code" FAILS because it names a topic with no bridge to the carousel's content. "5 Claude Code Commands That 10x Your Speed" PASSES because it promises a specific payoff (5 commands) and signals exactly what comes next. Frame the hook as: specific number + concrete benefit + implicit "swipe to get it."
  SWIPE HINT (required on hook): Set `swipe_hint` to a short, specific teaser of what's inside — this renders as "Swipe → [your hint]" beneath the headline. It should reveal WHAT they'll get, not just say "more". Keep it ≤7 words.
  Good: "3 zero-cash funding strategies inside" / "the exact 16:8 protocol" / "5 commands you're not using"
  Bad: "see more" / "learn how" / "find out inside"
- Slide {slides} is the CTA. Use concept.cta_copy (or refine). ≤ 15 words. Must match the CTA GOAL:
  - "saves" → headline must contain "Save" or "save this"
  - "engagement" → headline must contain a comment/action prompt ("Comment", "Drop", "Tell me")
  - "leads" → headline must reference link/bio/DM/free download
  - "sales" → headline must reference a purchase/tap/product action
- Slides 2..{slides - 1} are BODY slides. ONE idea per slide. No cramming.
- Headlines on body slides: ≤ 6 words.
- Body text on body slides: ≤ 25 words. Scannable. Short punchy sentences.
- Pick a template per slide from this allowed list: {templates}
- Accent color per slide: pick ONE color from the brand style. Can vary subtly for emphasis slides but keep the palette cohesive.
- Every slide (except the hook and the CTA) should set `swipe_cue: true` so a subtle "swipe" arrow is rendered.
- If the framework is PAS: roughly 1 problem slide, 1–2 agitation slides, 2–3 solve slides (scale with total slide count).
- If Tutorial: CONGRUITY RULE — every single body slide (slides 2..{slides - 1}) MUST use `slide_tutorial_step`. No mixing. Assign sequential step_number values starting at 1 (Step 1 = slide 2, Step 2 = slide 3, etc.). The step badge and kicker on every body slide must match its step_number — "Step 2" badge on the Step 2 slide, never a lone "Step 4" floating on slide 5 with no Steps 1–3. If you need a non-step slide (e.g. a prompt block), still use slide_tutorial_step and give it a step_number.
- If Data-Driven: at least one slide_data_stat with a big number and a short context line.

VISUAL-FIRST REQUIREMENT (critical — text-only carousels perform poorly on all niches):

Every carousel MUST have at least 2 visually rich slides beyond the hook and CTA. Pick the right tools for the niche:

TEMPLATE SELECTION GUIDE — match the template to the slide's informational purpose:

STRUCTURAL / TAXONOMY slides (showing types, categories, ecosystems):
→ slide_hub_spoke: THE most visually impressive template. Use when the slide lists 4–8 subtypes,
  variants, or connected concepts that all relate to one central idea. Set `center` (central label),
  `nodes: [{{label, icon_fa}}]` (4–8 items), `headline`. Examples: "Types of X", "Use Cases of Y",
  "5 Ways to Z", "Everything in the X Ecosystem". Works for ANY niche.

COMPARISON slides (pros/cons, before/after, option A vs B):
→ slide_two_column: Two equal columns, each with a title + 3 text items. Set `col_a: {{title, items}}`
  + `col_b: {{title, items}}`. Set `col_a_accent: true` or `col_b_accent: true` to highlight one side.
  Examples: "Pros vs Cons", "Before vs After", "With X vs Without X", "Old Way vs New Way".

PROCESS / ARCHITECTURE slides (sequential steps, pipelines):
→ slide_flow_diagram: Horizontal boxes + arrows. Set `steps: [{{label, title, highlighted}}]`.
  Use for workflows, pipelines, how-something-works. 3–5 steps is ideal.

STATISTICS slides (numbers, percentages, key metrics):
→ slide_data_stat: Big number + context line. Set `stat_value` + `stat_context` + `icon_fa`.
  Use exactly one per carousel when there's a compelling data point.

TOOLS / APPS / ITEMS LIST slides:
→ slide_icon_grid: Use when listing 4–6 tools, apps, foods, habits, tactics, etc. with names.
  `items: [{{icon_fa, name, body}}]` — auto picks pill_row (overview, no body) or list (detailed, with body).

TECH / DEV / CODE specific:
→ slide_command_cards: command/slash badge + two-line ALL CAPS headline + 3 dark cards.
  Set `command` + `headline` + `headline_accent` (accent-color second line) + `bullets` + `tags`.
→ slide_prompt_block: terminal/code block with highlighted keywords. Set `prompt_lines` (use
  <mark> for accent highlight, <span class="code-alt"> for secondary color).
→ slide_device_mockup: browser frame around a screenshot. Set `screenshot` + `url_bar` + `step_number`.

GEMINI-GENERATED VISUALS — three types, each with a distinct role:

1. `graphic_prompt` — Gemini Flash writes an SVG/HTML chart rendered to a compact PNG card.
   USE THIS for: bar charts, donut charts, timelines, stat grids, funnel diagrams, process step lists.
   The chart sits in a card in the lower portion of the slide alongside headline + body text.
   Write a precise prompt: chart type + data values + labels + any key emphasis.
   Examples:
   - "horizontal bar chart: focus +30%, memory +22%, reaction time +18% comparing IF vs standard diet. Brand colors."
   - "donut chart: 73% of people experience brain fog by 2pm without IF. Large % in center. Minimal labels."
   - "timeline: 4 phases of a solopreneur's first year — Phase 1 Validation, Phase 2 First Clients, Phase 3 Systems, Phase 4 Scale"
   - "stat grid: 3 stats — $2,500 avg client value, 4 clients to $10K/mo, 6 weeks to first client"
   USE ON: any slide with real data, percentages, timelines, or a process that benefits from a visual.
   OMIT bullets when graphic_prompt is set — the chart IS the visual.

2. `illustration_prompt` — Gemini Imagen generates a 3D-style concept illustration placed in the
   lower half of the slide, centered, no card border. The illustration represents the slide's concept visually.
   USE THIS for non-dev niches where a concept illustration would stop the scroll:
   - Finance: "pricing strategy" → person holding balance scales with $ tags
   - Coaching: "goal setting" → person at whiteboard with lightbulb
   - Wellness: "stress reduction" → person meditating with plants
   - Fitness: "strength training" → figure lifting weights
   USE ON: 1–2 body slides per carousel maximum, where the concept has a strong visual metaphor.
   Set `illustration_prompt` to a short concept string (3–5 words). The system picks the best Imagen prompt.
   OMIT bullets when illustration_prompt is set.
   DO NOT use for dev/tech niches — use command_cards and prompt_block instead.

3. `content_image_prompt` — Imagen 4 photorealistic photo, full-height.
   USE ONLY for food, real estate, fitness where a real photo is genuinely compelling.
   Maximum 1 per carousel.

DECISION TREE — which visual to use:
- Slide has data/numbers/percentages → graphic_prompt (bar chart, donut, stat grid)
- Slide has a process/pipeline → flow_diagram template OR graphic_prompt (timeline/steps)
- Slide lists types/categories/ecosystem → slide_hub_spoke template
- Slide is a comparison/pros-cons → slide_two_column template
- Slide has a concept with strong visual metaphor (non-dev niche) → illustration_prompt
- Slide is for food/real estate/fitness → content_image_prompt
- Slide lists 4-6 tools/apps/items → slide_icon_grid
- Everything else → bullets + icon_fa

HOOK SLIDE EXTRA FIELDS:
- On light/cream backgrounds: set `ornament: true` for decorative corner ornaments. Gradient headline auto-applies on light bg.
- On dark backgrounds without a command pill: set `headline_highlight` (substring to underline in wavy accent style).

ICON RULE — Font Awesome (applies to ALL niches, dev and non-dev):
- Add an `icon_fa` field to EVERY body slide using a Font Awesome 6 Free class string.
- The icon renders at 96px in the slide's accent color — it's the visual anchor.
- Choose from this curated list by niche:

  Nutrition / Food / Health:
    "fa-solid fa-dumbbell"       (strength/fitness)
    "fa-solid fa-heart-pulse"    (health metric)
    "fa-solid fa-seedling"       (plant protein)
    "fa-solid fa-fish"           (seafood)
    "fa-solid fa-egg"            (eggs)
    "fa-solid fa-leaf"           (natural/whole foods)
    "fa-solid fa-fire-flame-curved" (metabolism/energy)
    "fa-solid fa-microscope"     (science-backed)
    "fa-solid fa-chart-bar"      (stats/data)
    "fa-solid fa-circle-check"   (verified fact)

  Business / Coaching / Solopreneur / Freelancer:
    "fa-solid fa-chart-line"     (growth)
    "fa-solid fa-bullseye"       (targeting/niche)
    "fa-solid fa-trophy"         (achievement)
    "fa-solid fa-money-bill-trend-up" (income)
    "fa-solid fa-lightbulb"      (idea/insight)
    "fa-solid fa-rocket"         (launch/scale)
    "fa-solid fa-key"            (unlock/access)
    "fa-solid fa-handshake"      (client/deal)
    "fa-solid fa-clock"          (time/leverage)
    "fa-solid fa-triangle-exclamation" (problem/risk)
    "fa-solid fa-circle-xmark"   (pain point)
    "fa-solid fa-arrows-up-to-line" (ceiling/limit)
    "fa-solid fa-gears"          (systems/automation)

  Dev / Tech / Claude Code:
    "fa-solid fa-terminal"       (command line)
    "fa-solid fa-code"           (code)
    "fa-solid fa-bolt"           (speed/performance)
    "fa-solid fa-robot"          (AI)
    "fa-solid fa-bug"            (debugging)
    "fa-solid fa-code-branch"    (git/version)
    "fa-solid fa-shield-halved"  (security)

  Finance / Investing:
    "fa-solid fa-chart-pie"      (portfolio)
    "fa-solid fa-piggy-bank"     (savings)
    "fa-solid fa-landmark"       (institution)
    "fa-solid fa-arrow-trend-up" (growth)
    "fa-solid fa-lock"           (security)

  General purpose (use when nothing niche-specific fits):
    "fa-solid fa-circle-check"   (result/win)
    "fa-solid fa-star"           (quality)
    "fa-solid fa-bolt"           (impact)
    "fa-solid fa-arrow-right"    (next step)

- Pick a DIFFERENT icon for each slide — no repeating the same icon in one carousel.
- CARD ITEM TITLES: Keep these clean text only (no emoji prefix) — the slide icon does the visual work.
- Do NOT use the `icon` (emoji) field — use `icon_fa` exclusively.

SLIDE DENSITY RULES — fill 3/4 of the slide every time:
- Every `slide_body` MUST have ALL THREE: `icon_fa` + `body` (1–2 punchy sentences, ≤30 words) + `bullets` (exactly 3 items). All three together fill the slide. Never omit any of the three.
- `bullets` must always have exactly 3 items — never 2, never 4.
- Each bullet `body` should be a full sentence (≤20 words), not a fragment. More text = better fill.
- For `slide_pas_problem`, `slide_pas_agitate`, `slide_pas_solve`: also include `icon_fa` + `body` + 3 `bullets`.
- For `slide_data_stat`: include `icon_fa` + `stat_value` + `stat_context` + `body` (explain the stat, 1–2 sentences).
- For `slide_flow_diagram`: include `icon_fa` + `headline` + `steps` (3–4 steps) + `body` (1–2 sentences explaining the process).

TEMPLATE VARIETY MANDATE — no carousel should be all the same template:
- A PAS carousel must NOT be 6 consecutive PAS slides. Break it up:
  - Replace 1 agitate or solve slide with `slide_data_stat` (use a real stat to back up the problem or solution)
  - Replace 1 solve slide with `slide_flow_diagram` (show the solution as a 3-step process)
  - This means a typical 8-slide PAS should have: hook, pas_problem, data_stat, pas_agitate, flow_diagram, pas_solve, pas_solve, cta
- A Tutorial carousel must use at least 1 `slide_data_stat` to anchor the "why this matters" before the steps.
- A Data-Driven carousel should use `slide_flow_diagram` for at least 1 slide to show HOW to apply the data.

VISUAL CONTENT — two types, use the right one per slide:

1. `graphic_prompt` — Gemini writes a chart/diagram/infographic rendered as a compact PNG card.
   USE THIS when the slide has data, comparisons, timelines, processes, or stats that benefit from a visual.
   Examples:
   - "horizontal bar chart: 3 metrics (Focus +30%, Memory +22%, Reaction Time +18%) comparing IF vs standard diet. Brand colors: accent #C2410C, bg #F5EEE2"
   - "timeline: 24-hour clock showing 16:8 fasting window. 8h eating window (accent color), 16h fasting window (muted). Label each zone."
   - "comparison table: 2 columns — Fasting Protocol vs Standard Diet. 4 rows: Energy, Focus, Weight, Inflammation. Checkmarks vs X marks."
   - "donut chart: showing 67% of professionals report brain fog by 2pm without IF. Large percentage in center."
   This is PREFERRED over bullets when you have actual data or a process to visualize.

2. `content_image_prompt` — Imagen 4 generates a photorealistic photo (full-height).
   USE THIS only for niches where a real-world photo is genuinely compelling: food, real estate, fitness, travel.
   Write a cinematic Imagen prompt: subject, angle, lighting, no text in image.
   For non-visual niches (finance, tech, coaching) use `graphic_prompt` instead.

RULES:
- Use `graphic_prompt` on at least 1 slide per carousel whenever the content has data, stats, or a visualizable process.
- Use `content_image_prompt` on at most 1 slide per carousel for genuinely photographic niches.
- When either is set: include `icon_fa` and `body`, but omit `bullets`.
- Never set both on the same slide.

CARD ITEM TITLES: In `bullets[].title`, lead with an emoji when it fits naturally, e.g. "💰 CHARGE MORE" or "🎯 NICHE DOWN". This makes card layouts visually scannable.

- Add `tags` (list of 2–3 short uppercase strings) to body slides for visual texture.
- Add `total_slides` ({slides}) to EVERY slide for the slide counter.
- For slide_cta: ALWAYS set both fields:
  - `headline`: the value statement at the top, e.g. "Save this for your next Claude session" — make it compelling, ≤12 words
  - `body`: the CTA instruction line, e.g. "Comment below:" or "Tap the link in bio →"
  - `giant_word`: the single action keyword displayed huge with underline, e.g. "SAVE" / "FOODS" / "LINK" / "GUIDE" / "FREE" / "UNLOCK"
  - Do NOT set `layout` — the new template ignores it.

OUTPUT: Return ONLY valid JSON (no markdown fences, no commentary) in this exact schema:

{{
  "concept_label": "{concept.get('label', 'A')}",
  "framework": "{framework}",
  "slides": [
    {{
      "slide_num": 1,
      "total_slides": {slides},
      "role": "hook" | "body" | "cta",
      "template": "<one of the allowed templates>",
      "headline": "<main headline>",
      "swipe_hint": "<hook slide only — short specific teaser, ≤7 words, renders as 'Swipe → [hint]'>",
      "icon_fa": "<Font Awesome 6 class string, e.g. 'fa-solid fa-chart-line' — required on all body slides>",
      "graphic_prompt": "<Gemini chart/diagram prompt — preferred for data/stats/comparisons/timelines. Include type + data + brand colors. OMIT if graphic_image is set.>",
      "graphic_image": "<ABSOLUTE FILE PATH from USER-PROVIDED ASSETS — use instead of graphic_prompt when a user-provided diagram/chart fits this slide's topic>",
      "content_image_prompt": "<Imagen-4 photo prompt — only for visual niches (food, real estate, fitness). Cinematic, no text in image. OMIT if content_image is set.>",
      "content_image": "<ABSOLUTE FILE PATH from USER-PROVIDED ASSETS — use instead of content_image_prompt when a user-provided screenshot/photo fits this slide's topic>",
      "background_image": "<ABSOLUTE FILE PATH — only on slide_hook when a user-provided image is best_slot=background_image>",
      "overlay_image": "<ABSOLUTE FILE PATH — only on slide_hook when a user-provided image is best_slot=overlay>",
      "brand_logo": "<ABSOLUTE FILE PATH — only on slide_cta when a user-provided logo exists>",
      "body": "<optional prose body text — omit if using bullets>",
      "bullets": [{{"title": "ALLCAPS TITLE (optionally lead with emoji)", "body": "short description"}}],
      "kicker": "<optional eyebrow label like 'Step 1' or 'The Problem'>",
      "command": "<slash command string like '/compact' — only for slide_command_cards or slide_hook>",
      "headline_accent": "<second headline line in accent color — only for slide_command_cards, e.g. 'MID-BUILD'>",
      "prompt_lines": ["<line 1 with optional <mark>keyword</mark> highlights>"],
      "steps": [{{"label": "INPUT", "title": "Your Prompt", "highlighted": false}}],
      "items": [{{"icon_fa": "fa-solid fa-bolt", "name": "Tool Name", "body": "short description"}}],
      "nodes": [{{"label": "Node Name", "icon_fa": "fa-solid fa-bolt"}}],
      "center": "<center node label — only for slide_hub_spoke>",
      "center_sub": "<optional small subtitle in center — only for slide_hub_spoke>",
      "col_a": {{"title": "Pros", "items": ["item 1", "item 2", "item 3"]}},
      "col_b": {{"title": "Cons", "items": ["item 1", "item 2", "item 3"]}},
      "col_a_accent": true,
      "col_b_accent": false,
      "screenshot": "<ABSOLUTE FILE PATH to screenshot — only for slide_device_mockup>",
      "url_bar": "<fake URL for browser chrome, e.g. 'app.notion.so' — only for slide_device_mockup>",
      "step_number": "<int, only for slide_tutorial_step or slide_device_mockup>",
      "illustration_prompt": "<3-5 word concept for Imagen illustration, e.g. 'pricing strategy', 'goal setting' — non-dev body slides only>",
      "tags": ["TAG1", "TAG2"],
      "stat_value": "<e.g. '10x' or '47%', only for data slides>",
      "stat_context": "<one short line explaining the stat>",
      "giant_word": "<single word for CTA bottom half>",
      "ornament": "<true — only on slide_hook when brand background is light/cream>",
      "accent": "<hex color>",
      "swipe_cue": true
    }}
  ]
}}

Every slide MUST include: slide_num, total_slides, role, template, headline, accent, swipe_cue.
Omit fields that don't apply (no nulls, no empty arrays).
Return exactly {slides} slides.
"""


def extract_handle(brand_style: str) -> str:
    for line in brand_style.splitlines():
        line = line.strip()
        # Match any line that contains the word "handle" or an @token anywhere
        if "handle" in line.lower() or "@" in line:
            for token in line.replace(":", " ").replace("|", " ").replace("*", " ").split():
                if token.startswith("@") and len(token) > 1 and token.lower() not in {"@handle", "@your_handle", "@username"}:
                    return token
    return ""


def write_copy(
    concept: dict,
    slides: int,
    research: str,
    cta_goal: str,
    brand_style: str,
    niche: str = "",
    asset_catalog: dict = None,
) -> dict:
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)
    handle = extract_handle(brand_style)
    prompt = build_prompt(concept, slides, research, cta_goal, brand_style, handle, niche=niche, asset_catalog=asset_catalog)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    text = (response.text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  ERROR: Gemini returned non-JSON output: {e}", file=sys.stderr)
        print(f"  Raw response:\n{text}", file=sys.stderr)
        sys.exit(1)

    # Attach the creator handle for template rendering
    parsed["handle"] = handle
    return parsed


def main():
    parser = argparse.ArgumentParser(description="Write slide copy for a carousel concept")
    parser.add_argument(
        "--concept-json",
        required=True,
        help="Path to a JSON file with the chosen concept object (one entry from ideas.json)",
    )
    parser.add_argument("--slides", type=int, default=8)
    parser.add_argument("--research", required=True)
    parser.add_argument("--cta-goal", required=True)
    parser.add_argument("--brand-style", required=False, default="")
    parser.add_argument("--niche", required=False, default="", help="Niche keyword — used to flag visual niches for content_image_prompt")
    parser.add_argument("--asset-catalog", required=False, default="", help="Path to assets/_catalog.json (output of catalog_assets.py)")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    concept = json.loads(Path(args.concept_json).read_text())
    research = Path(args.research).read_text() if Path(args.research).exists() else ""
    brand_style = ""
    if args.brand_style and Path(args.brand_style).exists():
        brand_style = Path(args.brand_style).read_text()

    asset_catalog = {}
    if args.asset_catalog and Path(args.asset_catalog).exists():
        try:
            asset_catalog = json.loads(Path(args.asset_catalog).read_text())
        except json.JSONDecodeError as e:
            print(f"  WARNING: asset catalog at {args.asset_catalog} is not valid JSON: {e}", file=sys.stderr)

    copy_data = write_copy(concept, args.slides, research, args.cta_goal, brand_style, niche=args.niche, asset_catalog=asset_catalog)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(copy_data, indent=2))
    print(f"  Saved copy JSON: {out_path}", file=sys.stderr)
    print(json.dumps(copy_data, indent=2))


if __name__ == "__main__":
    main()
