# YouTube Thumbnails Skill for Claude Code

A Claude Code skill that generates viral YouTube thumbnail concepts (A/B/C/D) using competitive research, desire-loop psychology, and a two-model AI pipeline. You give Claude a video idea; you get back a 2×2 comparison grid of four distinct thumbnail directions, then iterate until one is right.

## What it does

1. You provide a video topic.
2. Claude searches YouTube for top-performing thumbnails in your niche and analyzes what's working.
3. The Desire Loop framework drives 4 distinct concept prompts (A/B/C/D).
4. All 4 thumbnails are generated in parallel using Gemini Vision (for prompt engineering) and Gemini Imagen (for image generation).
5. Results are combined into a 2×2 comparison grid.
6. You pick a direction and iterate until you're happy.

---

## Install

### 1. Clone into your Claude skills directory

```bash
git clone <this-repo-url> ~/.claude/skills/youtube-thumbnails
cd ~/.claude/skills/youtube-thumbnails
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

Requires Python 3.9+.

### 3. Add your API keys

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Key | Where to get it |
|---|---|
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| `SCRAPECREATORS_API_KEY` | [scrapecreators.com](https://scrapecreators.com) |

### 4. Add your headshot

Drop at least one photo into `headshots/` with a descriptive name so Claude can pick the right expression for each video:

```
headshots/your-name-surprised.png
headshots/your-name-happy.png
headshots/your-name-pointing.png
```

**Tips for a good headshot:**
- Clean or transparent background
- Good lighting, face clearly visible
- At least 800×800px

A character reference sheet (`{name}_character_sheet.png`) is auto-generated on first use — no manual setup needed.

### 5. Customize your brand style

Edit `brand_style_guide.md` with your channel's colors, fonts, and aesthetic. Claude reads this on every generation, so filling it in is what keeps your thumbnails visually consistent across videos. Skipping it means each thumbnail is styled from scratch based only on the concept prompt.

### 6. (Optional) Add logos and graphics

Drop logos, product screenshots, or diagrams into `assets/`. Only the ones you explicitly ask Claude to use in a given thumbnail will be passed to the generator. Logo reference sheets are auto-generated on first use.

---

## Quick start

Open Claude Code in any project folder and just tell Claude what you're making:

> "Make me 4 thumbnail options for a video called 'I tried every productivity app for 30 days'."

Claude will:
1. Ask clarifying questions (headshot choice, any logos to include)
2. Run competitive research on your niche
3. Propose 4 concept directions
4. Generate all 4 thumbnails in parallel
5. Show you a 2×2 comparison grid in `./workspace/<today>/<slug>/comparison.png`

Then you iterate:

> "Give me 4 variations of B."
> "Make C warmer and remove the text."
> "I'll go with A — save it."

---

## How it works

### The Desire Loop framework

Every concept prompt is built by answering four questions:

| Question | Why it matters |
|---|---|
| What **desire** does this video trigger? | Tells the model what feeling to evoke |
| What **pain** do viewers have right now? | Grounds the thumbnail in relatable tension |
| What **solution** does the video deliver? | Gives the "payoff" the thumbnail promises |
| What **curiosity gap** makes them click? | The hook that earns the click |

### Competitive research via ScrapeCreators

Before generating anything, the skill pulls 6 real top-performing thumbnails from YouTube in your niche, hands them to Gemini Vision, and extracts: dominant colors, text patterns, face/emotion usage, layout conventions, logos present, and — crucially — a contrarian "what would stand out" strategy. This analysis is passed into every concept prompt so your thumbnails are *designed to stand out*, not blend in.

### The two-model pipeline

Each of the 4 thumbnails is generated in two sequential AI calls:

**Call 1 — Gemini 2.5 Flash (Vision).** Receives your headshot, the concept brief, any logo reference sheets, and the niche research. Outputs a detailed generation prompt. Enforces rules like chest-up framing, ≤5-word text overlays, and logo-lighting-matches-scene.

**Call 2 — Gemini Imagen.** Receives the character sheet + logo sheets + written prompt as *actual image inputs*. Outputs a 16:9 thumbnail PNG.

### Why character sheets?

The first time you generate with a given headshot, Claude builds a multi-angle "turnaround" of you — front, profile, back, 3/4 views — and uses that sheet (not just your single headshot) as the identity anchor in every subsequent generation. This is why your face stays consistent across all 4 concepts even when the scenes look wildly different.

### Why logo sheets?

A raw logo PNG on a transparent background is ambiguous to an image model — it might try to typeset "YouTube" as text rather than reproduce the red-rectangle-with-play-triangle shape. A logo sheet shows the logo on 4 backgrounds (white, black, dark navy, gray), telling the model: *this is a visual mark to reproduce exactly, not text to typeset*.

---

## Output layout

Generated thumbnails land in **your current working directory**, not inside the skill:

```
<where-you-invoked-Claude>/
└── workspace/
    └── YYYY-MM-DD/
        └── <topic-slug>/
            ├── refs/youtube/
            │   ├── analysis.txt        ← the full niche research
            │   └── thumb_*.jpg         ← competitor thumbnails
            ├── batch-1/
            │   ├── comparison.png      ← 2×2 grid (main deliverable)
            │   ├── A.png / B.png / C.png / D.png
            │   └── A_prompt.txt, ...   ← exact Imagen prompts (debug)
            ├── batch-2/                ← created when you iterate
            └── batch-3/ ...
```

---

## File structure of the skill

```
~/.claude/skills/youtube-thumbnails/
├── SKILL.md                    ← the workflow Claude follows
├── README.md                   ← this file
├── requirements.txt
├── .env.example
├── .env                        ← your API keys (gitignored)
├── brand_style_guide.md        ← editable, read on every generation
├── tools/                      ← Python scripts (the deterministic layer)
│   ├── generate_thumbnail.py
│   ├── generate_headshot_sheet.py
│   ├── generate_logo_sheet.py
│   ├── combine_thumbnails.py
│   ├── search_examples.py
│   ├── search_logos.py
│   └── search_references.py
├── headshots/                  ← your photos (gitignored contents)
└── assets/                     ← your logos/graphics (gitignored contents)
```

---

## License

MIT. Use, modify, distribute freely. Attribution appreciated but not required.
