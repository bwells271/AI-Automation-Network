# Assets

Drop logos, product screenshots, or diagrams you want to appear in your thumbnails here.

**How it works:** when you start a thumbnail session, Claude will ask *"any logos or visuals you want included?"* — you name the specific files (e.g. `"use claude-logo.png and n8n-icon.png"`), and only those are passed to the generation model. The whole folder is never passed in bulk.

**Supported formats:** PNG, JPG, JPEG, WEBP, GIF, AVIF.

**Logo reference sheets are auto-generated on first use.**

The first time an asset is used, Claude generates a `{name}_sheet.png` alongside it — the logo on 4 backgrounds (white, black, dark navy, gray). This is what tells the image model *"this is a visual mark to reproduce exactly, not text to typeset"*. Sheets are reused on subsequent runs.

**Tips:**
- Clean PNGs with transparent backgrounds work best for logos
- One strong asset beats several weak ones
- The skill handles only the files you explicitly name — organize freely without worrying about clutter
