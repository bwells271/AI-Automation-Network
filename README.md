# Excalidraw Teaching Deck Skill for Claude Code

A Claude Code skill that turns a video idea plus supporting research into a multi-slide Excalidraw "teaching deck" — frameless 16:9 slides on one pannable canvas, each one a title, a short line of text, and a real diagram (never a bullet list). Built to record a talking-head or screen-share video against: pan/zoom from slide to slide as you talk.

## What it does

1. You give Claude a video idea plus any research, notes, a transcript, or a PDF.
2. Claude plans an ordered slide list — one idea, one visual pattern, per slide — checking pattern variety (timeline, funnel, tree, fan-out, ladder, comparison, etc.) so no two adjacent slides repeat the same shape.
3. Claude writes a small Node.js build script using the included layout toolkit (`deck_builder.mjs`) to lay out each slide in 1920×1080 coordinates.
4. Each slide renders to PNG via headless Chromium; Claude reads the PNG back and fixes clipped text, crossed arrows, or unbalanced composition before moving on.
5. The full deck is assembled into one pannable `.excalidraw` file in the AI Automation Network dark-neon brand style.

No API keys, no image generation calls — everything is deterministic vector rendering.

---

## Install

### 1. Clone into your Claude skills directory

```bash
git clone <this-repo-url> ~/.claude/skills/excalidraw-deck
cd ~/.claude/skills/excalidraw-deck
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
python3 -m playwright install chromium
```

Requires Python 3.11+.

### 3. Confirm Node.js is available

```bash
node --version
```

Any modern LTS works — the layout toolkit (`references/deck_builder.mjs`) only uses Node's built-in `fs` module, so there's nothing to `npm install`.

### 4. (Optional) Customize the brand

Edit `references/color-palette.md` — and keep the `C` palette object in `references/deck_builder.mjs` in sync with it — to match your own brand colors instead of the default dark-neon AI Automation Network look.

---

## Quick start

Open Claude Code in any project folder and hand Claude your video idea:

> "I want a teaching deck for a video on how RAG pipelines work. Here's my research: [paste notes/transcript/link]."

Claude will:
1. Plan the slide list and confirm scope with you if it's ambiguous
2. Write a build script against the toolkit and generate each slide
3. Render every slide to PNG, read it back, and self-correct against the design rules
4. Assemble everything into `deck-combined.excalidraw` in `./workspace/<topic-slug>/`

Then you iterate:

> "Slide 4's arrow crosses the label — fix it."
> "Give me a stronger diagram for slide 6, the tree pattern is overused."

Open the output in [excalidraw.com](https://excalidraw.com) (or the desktop app) and pan across the canvas while you record.

---

## How it works

### The design rules (enforced every time)

| Rule | Why |
|---|---|
| No frames, no slide-background rectangles | Slides are implied by spacing alone — keeps the canvas feeling like one continuous space, not a slideshow |
| Every slide pairs a diagram with a little text | Bullet-point slides don't hold attention on camera; a diagram gives the eye something to follow while you talk |
| No repeated pattern on adjacent slides | Forces genuine variety instead of the same box-and-arrow shape ten times in a row |
| Diagrams use real evidence — actual commands, config, names | Generic labeled boxes read as filler; concrete specifics read as substance |
| Slide count follows the research, never padded | A 3-point idea gets 5 slides, not 12 — length is earned, not templated |

### The build → render → fix loop

Each slide is authored as JavaScript (via the `deck_builder.mjs` toolkit) rather than hand-written JSON, which removes Excalidraw's element-schema boilerplate while leaving every coordinate and color decision to Claude. After each slide is written, it's rendered to a PNG through headless Chromium (Playwright) so Claude can visually check its own work — clipped text, arrows crossing shapes, unbalanced composition — before moving to the next slide, rather than authoring the whole deck blind.

---

## Output layout

Generated decks land in **your current working directory**, not inside the skill:

```
<where-you-invoked-Claude>/
└── workspace/
    └── <topic-slug>/
        ├── deck-combined.excalidraw   ← the full pannable deck (main deliverable)
        ├── deck-combined.png
        ├── slide-01.excalidraw / slide-01.png
        ├── slide-02.excalidraw / slide-02.png
        └── ...
```

---

## File structure of the skill

```
~/.claude/skills/excalidraw-deck/
├── SKILL.md                      ← the workflow Claude follows
├── README.md                     ← this file
├── requirements.txt
└── references/
    ├── deck_builder.mjs          ← the layout toolkit (slide(), head(), rect(), arrow(), writeDeck(), ...)
    ├── render_excalidraw.py      ← renders .excalidraw JSON → PNG via headless Chromium
    ├── render_template.html      ← Playwright render harness
    ├── color-palette.md          ← brand colors, mirrored as `C` in deck_builder.mjs
    ├── diagram-methodology.md    ← the visual pattern library + design methodology
    ├── element-templates.md      ← Excalidraw element format reference
    └── json-schema.md            ← the .excalidraw JSON schema
```

---

## License

MIT. Use, modify, distribute freely. Attribution appreciated but not required.
