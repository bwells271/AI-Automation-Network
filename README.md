# Instagram Carousels Skill for Claude Code

A Claude Code skill that generates high-converting Instagram carousels (typically 6–10 slides) using competitive research, proven storytelling frameworks (PAS / Tutorial / Data-Driven), and an HTML-to-PNG rendering pipeline (Playwright). You give Claude a niche; you get back a swipe-ready carousel + preview grid, then iterate until it ships.

## What it does

1. You provide a niche, slide count, CTA goal, and any logos to include.
2. Claude searches Instagram (via ScrapeCreators) for top-performing carousels in your niche and pulls out what's working.
3. Claude proposes 3–5 concept directions, each tagged with a framework (PAS / Tutorial / Data-Driven) and a hook style.
4. You pick one. Claude writes slide-by-slide copy following carousel best practices (one job per slide, hook ≤8 words, etc.).
5. Each slide is rendered to a 1080×1350 PNG via Jinja2 templates + Playwright. Pixel-perfect text — no AI image-gen text garbling.
6. You get a preview grid + post-ready PNGs in `./workspace/<today>/<niche-slug>/batch-1/`.
7. Iterate by slide, by CTA, or by framework.

---

## Install

### 1. Place into your Claude skills directory

```bash
git clone <this-repo-url> ~/.claude/skills/ig-carousels
cd ~/.claude/skills/ig-carousels
```

(Or symlink the `ig-carousels/` folder of this repo as `~/.claude/skills/ig-carousels/`.)

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
python3 -m playwright install chromium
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

### 4. Customize your brand style

Edit `brand_style_guide.md` with your brand colors (hex codes), @handle, and CTA voice. Every slide picks up these values via CSS variables. Skipping it means slides render with sensible defaults but no brand identity.

### 5. (Optional) Add logos and graphics

Drop logos or product screenshots into `assets/`. Logo reference sheets are auto-generated on first use.

---

## Quick start

Open Claude Code in any project folder and just tell Claude what you're making:

> "Make me an Instagram carousel for AI productivity tips for founders. 8 slides, the goal is engagement."

Claude will:
1. Confirm niche, slide count, CTA goal, and any logos
2. Pull top IG carousels in your niche and analyze them
3. Pitch 3–5 concept directions (PAS / Tutorial / Data-Driven)
4. Write slide-by-slide copy for the one you pick
5. Render all slides and show you a preview grid in `./workspace/<today>/<slug>/batch-1/preview.png`

Then you iterate:

> "Redo slide 4 with a stat instead."
> "Change the CTA to leads."
> "Try the Tutorial framework instead."

---

## How it works

### Carousel best practices baked in

Source: standard IG carousel guidance (hook = 80% of the weight, one job per slide, consistent brand system, swipe cues, CTA matched to funnel goal).

| Rule | Where it's enforced |
|---|---|
| 8-slide default (sweet spot 8–10) | Step 1 prompt |
| Slide 1 = hook with information gap | Ideation prompt + `slide_hook` template |
| One job per slide; ≤6-word body headlines, ≤25-word body text | Copywriting prompt + length caps |
| Framework = PAS / Tutorial / Data-Driven | Ideation + template set |
| Brand consistency (colors, fonts, handle) across slides | CSS variables in `_base.html.j2` |
| Swipe cue arrow on body slides | Auto-rendered when `swipe_cue: true` |
| CTA matched to funnel stage | Step 1 asks the goal |
| 1080×1350 (4:5 portrait) | Playwright viewport |

### Storytelling frameworks

Every concept is built around ONE framework so the slides have a clear story arc instead of being a random pile of tips:

- **PAS** — Problem → Agitate → Solve
- **Tutorial** — Behind-the-scenes step-by-step
- **Data-Driven** — Shocking stat → breakdown → actionable advice

### CTA → Funnel-stage matching

| Goal | Suggested CTA |
|---|---|
| Engagement | "Comment 'GUIDE' and I'll DM the full checklist." |
| Saves | "Save this for your next launch." |
| Leads | "Link in bio to download the free checklist." |
| Sales | "Tap the product tag to shop." |

### HTML/CSS rendering, not AI image generation

Slides are Jinja2 HTML templates rendered to PNG via Playwright at 1080×1350. This means:

- Text is pixel-perfect — no garbled words from image models
- Brand consistency is automatic — colors and fonts come from `brand_style_guide.md`
- Iterating on a single slide is fast — just change the copy JSON and re-render that slide

---

## Output layout

Generated carousels land in **your current working directory**, not inside the skill:

```
<where-you-invoked-Claude>/
└── workspace/
    └── YYYY-MM-DD/
        └── <niche-slug>/
            ├── refs/ig/
            │   ├── analysis.txt        ← niche research
            │   ├── posts.json          ← raw post metadata
            │   └── ig_post_*.jpg       ← competitor carousel covers
            ├── ideas.json              ← all proposed concepts
            ├── chosen.json             ← the concept you picked
            ├── batch-1/
            │   ├── copy.json           ← slide-by-slide copy
            │   ├── slide_01.png … slide_N.png  ← post-ready slides
            │   ├── preview.png         ← N-up grid (main deliverable)
            │   └── prompts/            ← rendered HTML (debug)
            ├── batch-2/                ← created when you iterate
            └── batch-3/ ...
```

---

## File structure of the skill

```
~/.claude/skills/ig-carousels/
├── SKILL.md                    ← the workflow Claude follows
├── README.md                   ← this file
├── requirements.txt
├── .env.example
├── .env                        ← your API keys (gitignored)
├── brand_style_guide.md        ← editable; turned into CSS variables
├── tools/
│   ├── search_ig_examples.py
│   ├── propose_carousel_ideas.py
│   ├── write_carousel_copy.py
│   ├── render_slide.py
│   ├── generate_carousel.py
│   ├── combine_carousel_preview.py
│   └── generate_logo_sheet.py
├── templates/
│   ├── _base.html.j2           ← shared canvas + brand CSS variables
│   ├── slide_hook.html.j2
│   ├── slide_pas_problem.html.j2
│   ├── slide_pas_agitate.html.j2
│   ├── slide_pas_solve.html.j2
│   ├── slide_tutorial_step.html.j2
│   ├── slide_data_stat.html.j2
│   ├── slide_quote.html.j2
│   ├── slide_body.html.j2
│   └── slide_cta.html.j2
└── assets/                     ← your logos/graphics (gitignored contents)
```

---

## License

MIT. Use, modify, distribute freely.
