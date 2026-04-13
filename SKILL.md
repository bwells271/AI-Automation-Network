---
name: youtube-thumbnails
description: Creates viral YouTube thumbnails using competitive research, desire-loop strategy, and AI image generation. TRIGGER whenever the user wants to make, create, design, or generate YouTube thumbnails, asks for thumbnail concepts for a video, or provides a video title/topic and wants visual options. Use this skill any time YouTube content creation involves visuals — even if the user doesn't say "thumbnail" explicitly.
---

# YouTube Thumbnail Skill

Generates viral YouTube thumbnail concepts (A/B/C/D) using competitive research, desire-loop psychology, and a two-model AI pipeline (Gemini Vision for prompt engineering → Gemini Imagen for generation). Produces a 2×2 comparison grid, then iterates on user feedback.

All commands below assume the skill is installed at `~/.claude/skills/youtube-thumbnails/`. Every code block opens with `SKILL_DIR=~/.claude/skills/youtube-thumbnails` so paths stay portable. Always use `python3`.

## Prerequisites

- **Headshots**: Creator photos live in `$SKILL_DIR/headshots/` with descriptive names (`tyler-surprised.png`, `tyler-happy.png`, etc.). A character reference sheet (`{name}_character_sheet.png`) is auto-generated on first run.
- **Assets** (optional): Logos, diagrams, or screenshots in `$SKILL_DIR/assets/`. Logo reference sheets are auto-generated on first use.
- **Brand style** (optional): `$SKILL_DIR/brand_style_guide.md` for colors, fonts, aesthetic preferences. Pass via `--brand-style`.
- **API keys**: `GEMINI_API_KEY` and `SCRAPECREATORS_API_KEY` in `$SKILL_DIR/.env`.
- **Dependencies**: `pip install -r $SKILL_DIR/requirements.txt`.

Generated thumbnails are saved to the user's current working directory under `./workspace/YYYY-MM-DD/<topic-slug>/` — they stay with the user's project, not inside the skill.

---

## The Exact Workflow — Follow Every Time

### Step 1 — INPUT: Gather Context

Ask these three questions in order. Do not proceed until all three are answered.

1. **"What's your video idea?"**
2. **"Do you have a headshot? Drop it in `$SKILL_DIR/headshots/` and let me know when it's in."**
3. **"Any logos, diagrams, or graphics you want in the thumbnail? Drop them in `$SKILL_DIR/assets/` and tell me which ones to use — or say no and the AI handles all visuals."**

Then check what's actually in the folders:

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
ls "$SKILL_DIR/headshots/"
ls "$SKILL_DIR/assets/"
```

If only one headshot exists, auto-select it. If multiple exist, suggest the best match for the topic:

- **Surprised / shocked** → confrontational or "you're doing it wrong" style
- **Pointing** → instructional or step-by-step
- **Happy / smiling** → transformation or success
- **Serious / neutral** → authority or trust-building

---

### Step 2 — Generate the Character Sheet (always — no exceptions)

Before any thumbnails, generate the character sheet for the selected headshot if one doesn't already exist. A character sheet is a multi-angle AI-generated turnaround (front, profile, back, 3/4 views) that gives the image model a complete identity blueprint — critical for identity consistency across generations.

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
python3 "$SKILL_DIR/tools/generate_headshot_sheet.py" "$SKILL_DIR/headshots/<name>.png"
```

- If `{name}_character_sheet.png` exists alongside the headshot → it is reused automatically, no regeneration needed.
- If it doesn't exist → run the command above before generating thumbnails.
- `generate_thumbnail.py` auto-generates it if missing, but running explicitly first lets you verify likeness before spending credits on all 4 thumbnails.

The character sheet uses Gemini Imagen with this turnaround prompt:

> "Professional character reference sheet based on the uploaded reference image. Technical model turnaround style, clean neutral plain background, realistic visual style. Composition: two horizontal rows. Top row: four full-body standing views (front, left profile, right profile, back). Bottom row: three close-up portraits (front, left profile, right profile). Maintain perfect identity consistency, relaxed A-pose, accurate anatomy, consistent lighting across all panels. Ultra-realistic, high-resolution output."

---

### Step 3 — Generate Logo Sheets for Any Specified Assets (always — no exceptions)

For every asset the user wants to use, ensure a logo sheet exists. A logo sheet shows the logo on 4 backgrounds (white, black, dark navy, gray) so the generation model treats it as a visual mark to reproduce — not text to typeset.

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
python3 "$SKILL_DIR/tools/generate_logo_sheet.py" "$SKILL_DIR/assets/<logo>.png"
```

- If `{name}_sheet.png` exists alongside the asset → it is reused automatically.
- `generate_thumbnail.py` auto-generates it if missing when `--refs` is passed, but check first.

---

### Step 4 — RESEARCH: Search YouTube for Competitor Thumbnails

Run the research tool to analyze what's working in this niche:

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
python3 "$SKILL_DIR/tools/search_examples.py" "<video topic>" \
  --output "workspace/YYYY-MM-DD/<topic-slug>/refs/youtube/"
```

This fetches 6 real competitor thumbnails via ScrapeCreators, passes them to Gemini Vision, and saves a detailed analysis to `analysis.txt` covering: dominant colors, text patterns, face/emotion use, layout conventions, logos present, and a contrarian stand-out strategy.

Read `analysis.txt`. Extract:

- What colors dominate this niche (to contrast against)
- What text/phrasing patterns are overused (to avoid)
- What's missing from existing thumbnails (your differentiator)

---

### Step 5 — STRATEGY: Define the Desire Loop and 4 Concepts

Before writing prompts, answer the four Desire Loop questions and show them to the user:

| Question | Answer |
|---|---|
| What **desire** does this video trigger? | |
| What **pain** do viewers have right now? | |
| What **solution** does the video deliver? | |
| What **curiosity gap** makes them click? | |

Using the Desire Loop + niche research, craft **4 distinct concept prompts** (A, B, C, D). Each must take a meaningfully different creative angle. Don't generate 4 variations of the same idea.

Archetypes:

- **Transformation** — before/after, result-focused
- **Shock / confrontation** — "you're doing it wrong", surprising claim
- **Authority** — expert reveal, credibility-first
- **Curiosity** — open loop, "no one tells you this"

Write all 4 prompts and describe each briefly to the user before generating.

---

### Step 6 — GENERATE: All 4 Thumbnails in Parallel

Launch all four generators simultaneously as background processes with log redirection, then wait.

**With user-specified assets (`--refs`):**

Pass only the exact files the user asked for — not the whole assets folder. Each named file's sheet is auto-generated if missing and passed guaranteed to the generation model.

Each batch gets its own numbered subfolder (`batch-1/`, `batch-2/`, etc.) so A/B/C/D always refer to the current batch and previous batches stay clearly separated.

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
BATCH="workspace/YYYY-MM-DD/<topic-slug>/batch-1"
NICHE=$(cat "workspace/YYYY-MM-DD/<topic-slug>/refs/youtube/analysis.txt")

python3 "$SKILL_DIR/tools/generate_thumbnail.py" \
  --concept A \
  --prompt "<concept A prompt>" \
  --headshot "$SKILL_DIR/headshots/<name>.png" \
  --refs "$SKILL_DIR/assets/<logo>.png" \
  --niche-insights "$NICHE" \
  --output "$BATCH/" > /tmp/thumb_A.log 2>&1 &

python3 "$SKILL_DIR/tools/generate_thumbnail.py" \
  --concept B \
  --prompt "<concept B prompt>" \
  --headshot "$SKILL_DIR/headshots/<name>.png" \
  --refs "$SKILL_DIR/assets/<logo>.png" \
  --niche-insights "$NICHE" \
  --output "$BATCH/" > /tmp/thumb_B.log 2>&1 &

python3 "$SKILL_DIR/tools/generate_thumbnail.py" \
  --concept C \
  --prompt "<concept C prompt>" \
  --headshot "$SKILL_DIR/headshots/<name>.png" \
  --refs "$SKILL_DIR/assets/<logo>.png" \
  --niche-insights "$NICHE" \
  --output "$BATCH/" > /tmp/thumb_C.log 2>&1 &

python3 "$SKILL_DIR/tools/generate_thumbnail.py" \
  --concept D \
  --prompt "<concept D prompt>" \
  --headshot "$SKILL_DIR/headshots/<name>.png" \
  --refs "$SKILL_DIR/assets/<logo>.png" \
  --niche-insights "$NICHE" \
  --output "$BATCH/" > /tmp/thumb_D.log 2>&1 &

wait && echo "ALL DONE"
```

**Without assets (AI handles all visuals):** same commands, omit `--refs`.

After `wait` completes, check logs to confirm all 4 succeeded:

```bash
grep -h "Character sheet\|Asset sheet\|Passing asset\|Saved:" /tmp/thumb_A.log /tmp/thumb_B.log /tmp/thumb_C.log /tmp/thumb_D.log
```

---

### Step 7 — COMBINE: Build the 2×2 Grid

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
BATCH="workspace/YYYY-MM-DD/<topic-slug>/batch-1"
python3 "$SKILL_DIR/tools/combine_thumbnails.py" \
  --inputs \
    "$BATCH/A.png" \
    "$BATCH/B.png" \
    "$BATCH/C.png" \
    "$BATCH/D.png" \
  --output "$BATCH/comparison.png"
```

---

### Step 8 — REVIEW & ITERATE

Show the user the comparison grid and describe each concept in one line:

```
workspace/YYYY-MM-DD/<topic-slug>/batch-1/comparison.png

A — <one-line description>
B — <one-line description>
C — <one-line description>
D — <one-line description>

Which direction do you want to go?
- Pick one to finalize
- Ask for 4 variations: "Give me 4 variations of B"
- Request changes: "Remove the text from A" / "Make C warmer" / "Try a dark background on D"
```

**If user picks one concept to iterate on:**

Use `--reference` to anchor variations to the original image.

```bash
SKILL_DIR=~/.claude/skills/youtube-thumbnails
python3 "$SKILL_DIR/tools/generate_thumbnail.py" \
  --concept "A-v2" \
  --prompt "<A concept with the requested change applied>" \
  --headshot "$SKILL_DIR/headshots/<name>.png" \
  --refs "$SKILL_DIR/assets/<logo>.png" \
  --reference "workspace/YYYY-MM-DD/<topic-slug>/batch-1/A.png" \
  --niche-insights "$NICHE" \
  --output "workspace/YYYY-MM-DD/<topic-slug>/batch-2/"
```

**If user wants 4 variations of one concept (e.g. B):**

Run B1, B2, B3, B4 in parallel with the same `&` / `wait` pattern from Step 6, each with a meaningfully different treatment (text style, color palette, composition, lighting). Anchor each to the original via `--reference "workspace/YYYY-MM-DD/<topic-slug>/batch-1/B.png"`. Output to `batch-2/`. Combine into a new grid.

Keep iterating until the user is happy.

---

## How the Two-Model Pipeline Works Internally

Every thumbnail call makes two sequential AI calls:

**Call 1 — Gemini 2.5 Flash (Vision, prompt engineering)**
Receives: headshot image + concept brief + asset sheets (if any) + niche insights.
Outputs: a detailed generation prompt.

Rules enforced inside the Vision prompt:

- Refer to the creator as *"the creator shown in the reference photo"* — never describe their appearance in text.
- Constrain expression to what is visible in the headshot — convey emotion through scene/lighting, not face.
- Chest-up framing always — never position creator "looking toward" or "standing next to" an object.
- Text overlays ≤5 words — longer text gets garbled by the generation model.
- Logos: describe placement/role only (*"the YouTube logo in the upper right"*) — never describe what they look like.
- Logo lighting: logos must pick up scene ambient light (glow, shadow, color tint) — not flat sticker overlays.

**Call 2 — gemini-3.1-flash-image-preview (Imagen, generation)**
Receives: character sheet + asset sheets (guaranteed) + written prompt.
Outputs: 16:9 PNG saved to the output directory.

The character sheet and asset sheets are passed as actual image inputs — not described in text. This is what makes identity and logo reproduction accurate.

---

## What Gets Auto-Generated and When

| Thing | Trigger | Saved as | Reused if exists |
|---|---|---|---|
| Character sheet | `generate_thumbnail.py` called with `--headshot` and no sheet found | `headshots/{name}_character_sheet.png` | Yes |
| Logo sheet | `generate_thumbnail.py` called with `--refs` and no sheet found | `assets/{name}_sheet.png` | Yes |

Both can also be generated manually before running thumbnails — recommended, so you can verify likeness and logo treatment before spending generation credits on all 4.

---

## API Keys (.env)

| Key | Used by |
|---|---|
| `GEMINI_API_KEY` | All Gemini calls — Vision prompt writing, Imagen generation, character sheet generation |
| `SCRAPECREATORS_API_KEY` | `search_examples.py` — YouTube competitor search |

---

## Asset Folders

- **`$SKILL_DIR/headshots/`** — creator headshots. One headshot per creator expression. Character sheet auto-generated alongside on first use.
- **`$SKILL_DIR/assets/`** — logos, diagrams, screenshots. Assets persist across sessions. Only pass the ones relevant to the current video via `--refs`. Logo sheets auto-generated alongside on first use.
- **`$SKILL_DIR/brand_style_guide.md`** — optional. Pass via `--brand-style "$SKILL_DIR/brand_style_guide.md"`.

---

## Output Layout

Generated thumbnails land in the **user's current working directory**, not inside the skill:

```
<user's cwd>/
└── workspace/
    └── YYYY-MM-DD/
        └── <topic-slug>/
            ├── refs/youtube/
            │   ├── analysis.txt        ← full niche research (source for --niche-insights)
            │   └── thumb_*.jpg         ← competitor thumbnails downloaded during research
            ├── batch-1/
            │   ├── comparison.png      ← 2×2 grid for this batch
            │   ├── A.png / B.png / C.png / D.png
            │   └── A_prompt.txt ...    ← Vision model output (debug)
            ├── batch-2/
            │   ├── comparison.png
            │   ├── A.png / B.png / C.png / D.png
            │   └── A_prompt.txt ...
            └── batch-3/ ...
```

---

## Continuing After the First Batch

If the user asks for more thumbnails or wants to iterate after a batch has been generated:

- **Same topic, more thumbnails** — re-read `analysis.txt` and the desire loop before writing new concept prompts. Every concept must be grounded in the existing research: dominant colors, overused patterns, what's missing from the niche, the stand-out strategy. Do not generate concepts from scratch.
- **New video topic** — start from Step 1 with fresh research and a new desire loop.
- **Iterating on one concept** (e.g. "give me 4 variations of B") — use `--reference` to anchor to the original image. Still ground the variation prompts in the niche insights.

Prompt quality drives output quality. The research exists so every prompt is specific and differentiated — use it on every subsequent batch, not just the first.
