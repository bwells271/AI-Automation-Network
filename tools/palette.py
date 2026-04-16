#!/usr/bin/env python3
"""
Palette utilities for ig-carousels: validate user-supplied color schemes
against virality/contrast heuristics, and apply curated presets.

Usage:
    # Validate the current brand style and print a report (exit 0 = pass, 1 = warnings)
    python3 tools/palette.py validate --brand-style brand_style_guide.md

    # List curated virality presets
    python3 tools/palette.py list

    # Apply a preset by name, rewriting the color rows in brand_style_guide.md
    python3 tools/palette.py apply --preset dark-neon --brand-style brand_style_guide.md

Presets are research-backed defaults for scroll-stopping Instagram carousels:
high contrast, one dominant background + one accent, no more than 2 hero hues.
"""

import argparse
import json
import re
import sys
from pathlib import Path


# Maps niche keywords to preset names. More specific matches come first.
NICHE_PRESET_MAP = [
    # Fitness / Gym / Athletic
    (
        {"fitness", "gym", "workout", "training", "strength", "cardio", "sports", "athletic",
         "muscle", "bodybuilding", "crossfit", "hiit", "running", "cycling", "lifting", "exercise"},
        "fitness-energy",
    ),
    # Finance / Investing / Wealth
    (
        {"finance", "investing", "stocks", "wealth", "money", "financial", "retirement",
         "portfolio", "trading", "real estate", "property", "budget", "savings", "income",
         "tax", "crypto", "blockchain", "fintech"},
        "finance-emerald",
    ),
    # Wellness / Mental Health / Mindfulness
    (
        {"wellness", "yoga", "meditation", "mindfulness", "mental health", "spiritual",
         "healing", "holistic", "breathwork", "stress", "anxiety", "therapy", "self care"},
        "wellness-sage",
    ),
    # Food / Nutrition / Cooking
    (
        {"food", "nutrition", "recipe", "cooking", "diet", "vegan", "organic", "meal",
         "restaurant", "baking", "chef", "culinary", "eat", "health food"},
        "food-warm",
    ),
    # Tech / Dev / AI / Engineering / Data
    (
        {"dev", "developer", "programming", "code", "coding", "software", "engineering",
         "ai", "machine learning", "data science", "saas", "startup", "cloud",
         "cybersecurity", "security", "python", "javascript", "api", "backend", "frontend"},
        "tech-dark",
    ),
    # Business / Coaching / Career / Productivity
    (
        {"business", "coaching", "entrepreneur", "solopreneur", "freelance", "marketing",
         "sales", "leadership", "productivity", "career", "consulting", "agency", "growth",
         "personal brand", "motivation", "mindset", "side hustle"},
        "business-bold",
    ),
    # Beauty / Skincare / Fashion / Lifestyle
    (
        {"beauty", "skincare", "fashion", "style", "makeup", "hair", "nails", "luxury",
         "lifestyle", "aesthetic", "design", "art", "interior", "photography"},
        "beauty-editorial",
    ),
    # Entertainment / Music / Gaming / Creator
    (
        {"trend", "hype", "pop", "culture", "music", "gaming", "entertainment", "meme",
         "viral", "creator", "influencer", "travel", "adventure", "nature"},
        "creator-vivid",
    ),
]


def niche_to_preset(niche: str) -> str:
    """Return the best-matching preset key for a given niche string."""
    niche_lower = niche.lower()
    for keywords, preset in NICHE_PRESET_MAP:
        if any(kw in niche_lower for kw in keywords):
            return preset
    # Default: business-bold is a safe, clean high-contrast choice
    return "business-bold"


PRESETS = {
    "fitness-energy": {
        "label": "Dark + Electric Green",
        "why": "High-energy dark background with electric green accent — native feel for fitness, gym, and sports content.",
        "colors": {
            "primary": "#0D1A0D",
            "accent": "#22C55E",
            "background": "#080F08",
            "text": "#F0FFF0",
            "muted": "#86EFAC",
        },
    },
    "finance-emerald": {
        "label": "Deep Dark + Emerald",
        "why": "Deep charcoal with emerald green — evokes wealth, growth, and trust for finance and investing niches.",
        "colors": {
            "primary": "#052E16",
            "accent": "#10B981",
            "background": "#030F07",
            "text": "#F9FAFB",
            "muted": "#6EE7B7",
        },
    },
    "wellness-sage": {
        "label": "Cream + Sage Green",
        "why": "Warm cream with sage green — calming, organic feel native to wellness, yoga, and mindfulness content.",
        "colors": {
            "primary": "#1C2B1C",
            "accent": "#4D7C5F",
            "background": "#F5F0E8",
            "text": "#1C2B1C",
            "muted": "#7A8C7A",
        },
    },
    "food-warm": {
        "label": "Cream + Terracotta",
        "why": "Warm off-white + deep terracotta — feels hand-crafted and premium for food, nutrition, and recipe content.",
        "colors": {
            "primary": "#1A1715",
            "accent": "#C2410C",
            "background": "#F5EEE2",
            "text": "#1A1715",
            "muted": "#7A6E5F",
        },
    },
    "tech-dark": {
        "label": "Dark + Electric Cyan",
        "why": "High-contrast dark mode with vivid cyan — the standard for dev, AI, and engineering content.",
        "colors": {
            "primary": "#0A0A14",
            "accent": "#06B6D4",
            "background": "#050510",
            "text": "#F0F9FF",
            "muted": "#94A3B8",
        },
    },
    "business-bold": {
        "label": "White + Electric Blue",
        "why": "Clean editorial white with bold electric blue — confident, professional look for business and coaching niches.",
        "colors": {
            "primary": "#0B0B0B",
            "accent": "#2563EB",
            "background": "#FFFFFF",
            "text": "#0B0B0B",
            "muted": "#6B7280",
        },
    },
    "beauty-editorial": {
        "label": "Warm Black + Gold",
        "why": "Rich warm black with gold accent — luxurious, editorial feel for beauty, fashion, and lifestyle content.",
        "colors": {
            "primary": "#1A1208",
            "accent": "#D4A017",
            "background": "#0F0B05",
            "text": "#FDF8F0",
            "muted": "#A8956A",
        },
    },
    "creator-vivid": {
        "label": "Deep Navy + Hot Pink",
        "why": "Deep navy with vivid pink — stops the scroll for entertainment, music, gaming, and creator content.",
        "colors": {
            "primary": "#0F1028",
            "accent": "#F472B6",
            "background": "#0B0C1F",
            "text": "#FAFAFA",
            "muted": "#A1A1AA",
        },
    },
}


COLOR_LABELS = ("primary", "accent", "background", "text", "muted")

PLACEHOLDER_HEXES = {"#000000", "#FFFFFF"}  # not bad per se, but warn if BOTH are defaults


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = relative_luminance(hex_to_rgb(fg_hex))
    l2 = relative_luminance(hex_to_rgb(bg_hex))
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def parse_colors(brand_md: str) -> dict:
    colors: dict[str, str] = {}
    for line in brand_md.splitlines():
        lower = line.lower()
        hex_match = re.search(r"#[0-9a-fA-F]{3,8}", line)
        if not hex_match:
            continue
        for label in COLOR_LABELS:
            if label in lower and label not in colors:
                colors[label] = hex_match.group(0).upper()
                break
    return colors


def validate(colors: dict) -> list[dict]:
    issues: list[dict] = []

    for label in COLOR_LABELS:
        if label not in colors:
            issues.append({"severity": "warn", "msg": f"Missing color: {label}"})

    if "text" in colors and "background" in colors:
        ratio = contrast_ratio(colors["text"], colors["background"])
        if ratio < 4.5:
            issues.append({
                "severity": "fail",
                "msg": f"Text-on-background contrast {ratio:.2f}:1 fails WCAG AA (need ≥4.5:1). Slides will be hard to read.",
            })
        elif ratio < 7:
            issues.append({
                "severity": "info",
                "msg": f"Text contrast {ratio:.2f}:1 passes AA but not AAA (≥7:1).",
            })

    if "accent" in colors and "background" in colors:
        ratio = contrast_ratio(colors["accent"], colors["background"])
        if ratio < 3:
            issues.append({
                "severity": "fail",
                "msg": f"Accent-on-background contrast {ratio:.2f}:1 is too low (need ≥3:1). Accent won't pop on scroll.",
            })

    # Flag pastel / washed palettes: all colors clustered in mid-luminance range
    lums = [relative_luminance(hex_to_rgb(v)) for v in colors.values()]
    if lums and max(lums) - min(lums) < 0.35:
        issues.append({
            "severity": "warn",
            "msg": "Palette is low-dynamic-range (all colors similar luminance). Will look washed-out on IG — consider more contrast between background and text.",
        })

    return issues


def format_report(colors: dict, issues: list[dict]) -> str:
    lines = ["Palette validation report", "=" * 28, ""]
    lines.append("Colors parsed from brand_style_guide.md:")
    for label in COLOR_LABELS:
        lines.append(f"  {label:12s} {colors.get(label, '(missing)')}")
    lines.append("")
    if not issues:
        lines.append("  ✓ No issues. Palette is virality-ready.")
    else:
        for i in issues:
            prefix = {"fail": "  ✗", "warn": "  !", "info": "  i"}.get(i["severity"], "  -")
            lines.append(f"{prefix} [{i['severity'].upper()}] {i['msg']}")
    lines.append("")
    return "\n".join(lines)


def list_presets() -> str:
    out = ["Curated virality presets:", "=" * 26, ""]
    for key, p in PRESETS.items():
        out.append(f"  {key:20s} {p['label']}")
        out.append(f"  {'':20s} {p['why']}")
        for label in COLOR_LABELS:
            out.append(f"  {'':20s}   {label:11s} {p['colors'][label]}")
        out.append("")
    return "\n".join(out)


def apply_preset(preset_key: str, brand_style_path: Path) -> None:
    if preset_key not in PRESETS:
        print(f"  ERROR: unknown preset '{preset_key}'. Run 'list' to see options.", file=sys.stderr)
        sys.exit(1)

    preset = PRESETS[preset_key]
    md = brand_style_path.read_text()
    new_lines: list[str] = []
    for line in md.splitlines():
        lower = line.lower()
        replaced = False
        for label in COLOR_LABELS:
            # Match lines like "- **Primary**: #XXXXXX"
            if f"**{label}**" in lower and re.search(r"#[0-9a-fA-F]{3,8}", line):
                new_line = re.sub(r"#[0-9a-fA-F]{3,8}", preset["colors"][label], line, count=1)
                new_lines.append(new_line)
                replaced = True
                break
        if not replaced:
            new_lines.append(line)
    brand_style_path.write_text("\n".join(new_lines) + ("\n" if md.endswith("\n") else ""))
    print(f"  Applied preset '{preset_key}' → {brand_style_path}", file=sys.stderr)
    print(f"  {preset['label']}: {preset['why']}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Palette validation + presets for ig-carousels")
    sub = parser.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="Validate colors in brand_style_guide.md")
    v.add_argument("--brand-style", required=True)
    v.add_argument("--json", action="store_true", help="Emit JSON instead of a text report")

    sub.add_parser("list", help="List curated virality presets")

    a = sub.add_parser("apply", help="Apply a preset to brand_style_guide.md")
    a.add_argument("--preset", help="Preset name. If omitted, --niche is required.")
    a.add_argument("--niche", help="Auto-select the best preset for this niche.")
    a.add_argument("--brand-style", required=True)

    args = parser.parse_args()

    if args.cmd == "validate":
        brand_md = Path(args.brand_style).read_text()
        colors = parse_colors(brand_md)
        issues = validate(colors)
        if args.json:
            print(json.dumps({"colors": colors, "issues": issues}, indent=2))
        else:
            print(format_report(colors, issues))
        has_fail = any(i["severity"] == "fail" for i in issues)
        sys.exit(1 if has_fail else 0)

    if args.cmd == "list":
        print(list_presets())
        return

    if args.cmd == "apply":
        if args.preset:
            preset_key = args.preset
        elif args.niche:
            preset_key = niche_to_preset(args.niche)
            print(f"  Niche '{args.niche}' → auto-selected preset '{preset_key}'", file=sys.stderr)
        else:
            print("  ERROR: provide --preset or --niche", file=sys.stderr)
            sys.exit(1)
        apply_preset(preset_key, Path(args.brand_style))
        return


if __name__ == "__main__":
    main()
