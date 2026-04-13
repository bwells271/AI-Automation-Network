#!/usr/bin/env python3
"""
export_pdf.py — Convert a viral-content-ideas markdown report to a professional PDF.

Usage:
    python skills/viral-content-ideas/scripts/export_pdf.py --input skills/viral-content-ideas/.tmp/viral-content-ideas-<slug>-<date>.md
    python skills/viral-content-ideas/scripts/export_pdf.py --input skills/viral-content-ideas/.tmp/viral-content-ideas-<slug>-<date>.md --output /custom/path.pdf

Output lands in skills/viral-content-ideas/reports/<YYYY-MM-DD>/<slug>.pdf by default.
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import BalancedColumns

# ─── Color Palette ────────────────────────────────────────────────────────────

NAVY        = colors.HexColor("#0F1C3F")
ACCENT      = colors.HexColor("#3B5BDB")
ACCENT_SOFT = colors.HexColor("#EEF2FF")
TEAL        = colors.HexColor("#0D9488")
TEAL_SOFT   = colors.HexColor("#F0FDFA")
GOLD        = colors.HexColor("#D97706")
GOLD_SOFT   = colors.HexColor("#FFFBEB")
SLATE       = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#94A3B8")
BODY        = colors.HexColor("#1E293B")
ROW_ALT     = colors.HexColor("#F8FAFC")
RULE        = colors.HexColor("#E2E8F0")
WHITE       = colors.white
RED_SOFT    = colors.HexColor("#FEF2F2")
RED_ACCENT  = colors.HexColor("#DC2626")

SECTION_COLORS = [
    (ACCENT,     ACCENT_SOFT),   # Section 1
    (TEAL,       TEAL_SOFT),     # Section 2
    (ACCENT,     ACCENT_SOFT),   # Section 3
    (TEAL,       TEAL_SOFT),     # Section 4
    (ACCENT,     ACCENT_SOFT),   # Section 5
    (RED_ACCENT, RED_SOFT),      # Section 6 (positioning — stands out)
]

# ─── Style Factory ────────────────────────────────────────────────────────────

def make_styles():
    base = getSampleStyleSheet()

    def ps(name, **kw):
        return ParagraphStyle(name=name, **kw)

    return {
        "cover_title": ps(
            "cover_title",
            fontName="Helvetica-Bold", fontSize=28, leading=34,
            textColor=WHITE, alignment=TA_CENTER,
        ),
        "cover_niche": ps(
            "cover_niche",
            fontName="Helvetica", fontSize=15, leading=20,
            textColor=colors.HexColor("#CBD5E1"), alignment=TA_CENTER,
        ),
        "cover_meta": ps(
            "cover_meta",
            fontName="Helvetica", fontSize=10, leading=14,
            textColor=colors.HexColor("#94A3B8"), alignment=TA_CENTER,
        ),
        "section_header": ps(
            "section_header",
            fontName="Helvetica-Bold", fontSize=13, leading=18,
            textColor=WHITE, spaceAfter=2,
        ),
        "subsection_header": ps(
            "subsection_header",
            fontName="Helvetica-Bold", fontSize=10.5, leading=14,
            textColor=NAVY, spaceBefore=8, spaceAfter=4,
        ),
        "body": ps(
            "body",
            fontName="Helvetica", fontSize=9, leading=13,
            textColor=BODY, spaceAfter=4,
        ),
        "body_bold": ps(
            "body_bold",
            fontName="Helvetica-Bold", fontSize=9, leading=13,
            textColor=BODY, spaceAfter=4,
        ),
        "idea_title": ps(
            "idea_title",
            fontName="Helvetica-Bold", fontSize=10, leading=14,
            textColor=NAVY, spaceBefore=6, spaceAfter=2,
        ),
        "idea_hook": ps(
            "idea_hook",
            fontName="Helvetica-Oblique", fontSize=9, leading=13,
            textColor=SLATE, spaceAfter=2, leftIndent=10,
        ),
        "bullet": ps(
            "bullet",
            fontName="Helvetica", fontSize=8.5, leading=12,
            textColor=BODY, leftIndent=16, spaceAfter=1,
            bulletIndent=6, bulletText="•",
        ),
        "table_header": ps(
            "table_header",
            fontName="Helvetica-Bold", fontSize=8, leading=10,
            textColor=WHITE, alignment=TA_CENTER,
        ),
        "table_cell": ps(
            "table_cell",
            fontName="Helvetica", fontSize=7.5, leading=10,
            textColor=BODY,
        ),
        "table_cell_link": ps(
            "table_cell_link",
            fontName="Helvetica", fontSize=7.5, leading=10,
            textColor=ACCENT,
        ),
        "meta_label": ps(
            "meta_label",
            fontName="Helvetica-Bold", fontSize=8.5, leading=12,
            textColor=SLATE,
        ),
        "meta_value": ps(
            "meta_value",
            fontName="Helvetica", fontSize=8.5, leading=12,
            textColor=BODY,
        ),
        "footer": ps(
            "footer",
            fontName="Helvetica", fontSize=7.5, leading=10,
            textColor=SLATE_LIGHT, alignment=TA_CENTER,
        ),
        "note": ps(
            "note",
            fontName="Helvetica-Oblique", fontSize=8.5, leading=12,
            textColor=SLATE, spaceAfter=6,
        ),
        "newsletter_subject": ps(
            "newsletter_subject",
            fontName="Helvetica-Bold", fontSize=9.5, leading=13,
            textColor=NAVY, spaceBefore=6, spaceAfter=2,
        ),
        "positioning_obs": ps(
            "positioning_obs",
            fontName="Helvetica-Bold", fontSize=9.5, leading=13,
            textColor=RED_ACCENT, spaceBefore=6, spaceAfter=2,
        ),
    }


# ─── Markdown Helpers ─────────────────────────────────────────────────────────

def inline_to_rl(text):
    """Convert inline markdown to ReportLab XML markup with clickable links."""
    # Escape raw ampersands first (before we add XML tags)
    text = re.sub(r'&(?!(?:amp|lt|gt|quot|apos|#);)', '&amp;', text)
    # [label](url) → clickable blue underlined link
    def _link(m):
        label = m.group(1)
        url   = m.group(2)
        # Sanitize URL: escape any stray quotes/angle-brackets
        url = url.replace('"', '%22').replace('<', '%3C').replace('>', '%3E')
        return f'<a href="{url}"><font color="#3B5BDB"><u>{label}</u></font></a>'
    text = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', _link, text)
    # Bold / italic / code
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'\*(.+?)\*',     r'<i>\1</i>', text)
    text = re.sub(r'`([^`]+)`', r'<font name="Courier" size="8">\1</font>', text)
    return text


def md_to_rl(text, style):
    """Wrap inline_to_rl result in a Paragraph."""
    return Paragraph(inline_to_rl(text), style)


def strip_md(text):
    """Strip all markdown formatting to plain text (no links, no markup)."""
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    return text.strip()


def extract_link(text):
    """Pull the first URL from a markdown link, or None."""
    m = re.search(r'\[([^\]]+)\]\(([^\)]+)\)', text)
    return m.group(2) if m else None


# ─── Page Template ────────────────────────────────────────────────────────────

class ReportDoc(BaseDocTemplate):
    def __init__(self, filename, title, niche, date_str, **kw):
        super().__init__(filename, **kw)
        self.report_title = title
        self.report_niche = niche
        self.report_date  = date_str

        # self.width / self.height are already the *content* dimensions after
        # margins are subtracted by BaseDocTemplate — don't subtract again.
        content_frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="normal",
            leftPadding=0, rightPadding=0,
            topPadding=0,  bottomPadding=0,
        )
        self.addPageTemplates([
            PageTemplate(id="main", frames=[content_frame], onPage=self._draw_page),
        ])

    def _draw_page(self, canvas, doc):
        canvas.saveState()
        w, h = doc.pagesize

        # Top bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 0.35 * inch, w, 0.35 * inch, fill=1, stroke=0)

        # Bottom bar
        canvas.setFillColor(RULE)
        canvas.rect(0, 0, w, 0.35 * inch, fill=1, stroke=0)

        # Page number + footer text
        canvas.setFillColor(SLATE)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawCentredString(
            w / 2, 0.12 * inch,
            f"{doc.report_niche}  ·  {doc.report_date}  ·  Page {doc.page}",
        )

        canvas.restoreState()


# ─── Cover Page ───────────────────────────────────────────────────────────────

def build_cover(styles, title, niche, date_str, data_line, keywords_line, icp_line=""):
    story = []
    page_w, page_h = LETTER
    margin = 0.65 * inch
    usable_w = page_w - 2 * margin

    # Dark hero block
    hero_h = 2.6 * inch
    cover_table = Table(
        [[
            Paragraph("VIRAL CONTENT PLAYBOOK", ParagraphStyle(
                "ct_label", fontName="Helvetica-Bold", fontSize=8,
                textColor=colors.HexColor("#7C9FFF"), alignment=TA_CENTER,
                spaceAfter=6, letterSpacing=3,
            )),
        ]],
        colWidths=[usable_w],
    )
    # We'll do cover manually via paragraphs inside a colored box via Table
    cover_inner = [
        Paragraph(
            "VIRAL CONTENT PLAYBOOK",
            ParagraphStyle("cl2", fontName="Helvetica-Bold", fontSize=8,
                           textColor=colors.HexColor("#7C9FFF"), alignment=TA_CENTER,
                           spaceAfter=4, letterSpacing=2),
        ),
        Spacer(1, 6),
        Paragraph(title, styles["cover_title"]),
        Spacer(1, 10),
        Paragraph(niche, styles["cover_niche"]),
        Spacer(1, 8),
        Paragraph(date_str, styles["cover_meta"]),
    ]

    cover_table = Table([[cover_inner]], colWidths=[usable_w])
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING",    (0, 0), (-1, -1), 28),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 28),
        ("LEFTPADDING",   (0, 0), (-1, -1), 20),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 20),
        ("ROUNDEDCORNERS", (0, 0), (-1, -1), [6, 6, 6, 6]),
    ]))
    story.append(cover_table)
    story.append(Spacer(1, 14))

    # Stats bar
    if data_line:
        stats = Table([[
            Paragraph(f"<b>Data snapshot</b><br/>{data_line}", ParagraphStyle(
                "stat_cell", fontName="Helvetica", fontSize=8.5, leading=13,
                textColor=BODY, alignment=TA_CENTER,
            )),
        ]], colWidths=[usable_w])
        stats.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), ACCENT_SOFT),
            ("TOPPADDING",    (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
            ("LINEBELOW",     (0, 0), (-1, -1), 1, ACCENT),
        ]))
        story.append(stats)
        story.append(Spacer(1, 10))

    # ICP callout box
    if icp_line:
        icp_table = Table([[
            Paragraph(
                f'<b><font color="#0D9488">ICP</font></b>  '
                f'<font color="#475569">{strip_md(icp_line)}</font>',
                ParagraphStyle("icp_cell", fontName="Helvetica", fontSize=8.5, leading=13,
                               textColor=BODY),
            ),
        ]], colWidths=[usable_w])
        icp_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), TEAL_SOFT),
            ("TOPPADDING",    (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING",   (0, 0), (-1, -1), 12),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
            ("LINEBELOW",     (0, 0), (-1, -1), 1.5, TEAL),
        ]))
        story.append(icp_table)
        story.append(Spacer(1, 8))

    # Keywords
    if keywords_line:
        kw_clean = strip_md(keywords_line)
        kw_p = Paragraph(
            f"<b>Keywords searched:</b>  {kw_clean}",
            ParagraphStyle("kw", fontName="Helvetica", fontSize=8, leading=12,
                           textColor=SLATE, spaceAfter=4),
        )
        story.append(kw_p)

    story.append(HRFlowable(width="100%", thickness=1, color=RULE, spaceAfter=6, spaceBefore=6))
    return story


# ─── Section Header ───────────────────────────────────────────────────────────

def section_header_block(number, title, usable_w, color_pair):
    accent, soft = color_pair
    label = Table(
        [[Paragraph(f"{number}. {title}", ParagraphStyle(
            "sh_inner", fontName="Helvetica-Bold", fontSize=12, leading=16,
            textColor=WHITE,
        ))]],
        colWidths=[usable_w],
    )
    label.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), accent),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
    ]))
    return label


# ─── Table Parser ─────────────────────────────────────────────────────────────

def parse_md_table(lines, styles, usable_w, color_pair):
    """Parse a markdown table block into a reportlab Table."""
    accent, soft = color_pair
    rows_raw = []
    for line in lines:
        if re.match(r'\|[-| :]+\|', line):
            continue  # separator row
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        rows_raw.append(cells)

    if not rows_raw:
        return None

    num_cols = max(len(r) for r in rows_raw)

    # Normalize column widths by header content
    header = rows_raw[0]

    # Heuristic widths based on header labels
    def col_width(label):
        low = label.lower()
        if any(k in low for k in ["title", "headline", "subject", "idea"]):
            return 0.38
        if any(k in low for k in ["channel", "source", "why"]):
            return 0.18
        if any(k in low for k in ["views", "dur", "date", "published", "#"]):
            return 0.09
        if any(k in low for k in ["link"]):
            return 0.06
        return 0.12

    raw_ratios = [col_width(h) for h in header[:num_cols]]
    total = sum(raw_ratios) or 1
    col_widths = [usable_w * (r / total) for r in raw_ratios]

    # Identify which columns are "link-only" (header label == "link")
    link_col_indices = {
        j for j, h in enumerate(header[:num_cols])
        if "link" in h.lower()
    }

    table_data = []
    for i, row in enumerate(rows_raw):
        # Pad or trim to num_cols
        row = (row + [""] * num_cols)[:num_cols]
        if i == 0:
            cells = [Paragraph(strip_md(c), styles["table_header"]) for c in row]
        else:
            cells = []
            for j, c in enumerate(row):
                if j in link_col_indices:
                    # Render link column as centered clickable symbol
                    url = extract_link(c)
                    if url:
                        url = url.replace('"', '%22')
                        markup = f'<a href="{url}"><font color="#3B5BDB"><u>&#9654;</u></font></a>'
                    else:
                        markup = strip_md(c)
                    link_style = ParagraphStyle(
                        "tc_link", fontName="Helvetica", fontSize=8, leading=11,
                        textColor=ACCENT, alignment=TA_CENTER,
                    )
                    cells.append(Paragraph(markup, link_style))
                else:
                    # Use inline_to_rl so embedded links (e.g. headlines) are clickable
                    cells.append(Paragraph(inline_to_rl(c), styles["table_cell"]))
        table_data.append(cells)

    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND",    (0, 0), (-1, 0), accent),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0), 7.5),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
        ("GRID",          (0, 0), (-1, -1), 0.5, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


# ─── Idea Block Parser ────────────────────────────────────────────────────────

def parse_idea_block(number, title, body_lines, styles, usable_w, color_pair):
    """Render a numbered idea as a styled card."""
    accent, soft = color_pair
    story = []

    header_cell = Table(
        [[Paragraph(f"{number}. {strip_md(title)}", ParagraphStyle(
            "idea_num", fontName="Helvetica-Bold", fontSize=10, leading=14,
            textColor=WHITE,
        ))]],
        colWidths=[usable_w],
    )
    header_cell.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), accent),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
    ]))

    body_parts = []
    for line in body_lines:
        line = line.strip()
        if not line:
            continue
        # Sub-bullet (- **Key:** value with possible links)
        m = re.match(r'^-\s+\*\*(.+?)\*\*[:\s]\s*(.*)', line)
        if m:
            key, val = m.group(1), m.group(2)
            val_markup = inline_to_rl(val)
            body_parts.append(Paragraph(
                f'<font color="#475569"><b>{key}:</b></font>  {val_markup}',
                ParagraphStyle("idea_kv", fontName="Helvetica", fontSize=8.5, leading=12,
                               textColor=BODY, leftIndent=10, spaceAfter=2),
            ))
        elif line.startswith("- "):
            body_parts.append(Paragraph(
                inline_to_rl(line[2:]),
                ParagraphStyle("idea_li", fontName="Helvetica", fontSize=8.5, leading=12,
                               textColor=BODY, leftIndent=16, spaceAfter=1,
                               bulletIndent=6, bulletText="•"),
            ))
        else:
            body_parts.append(Paragraph(
                inline_to_rl(line),
                ParagraphStyle("idea_plain", fontName="Helvetica", fontSize=8.5, leading=12,
                               textColor=BODY, leftIndent=10, spaceAfter=2),
            ))

    body_cell = Table(
        [[body_parts]],
        colWidths=[usable_w],
    )
    body_cell.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), soft),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, accent),
    ]))

    card = KeepTogether([header_cell, body_cell, Spacer(1, 6)])
    return card


# ─── Main Parser ─────────────────────────────────────────────────────────────

def parse_markdown(md_text, styles, usable_w):
    lines = md_text.splitlines()
    story = []

    title = "Viral Content Playbook"
    niche = ""
    icp_line = ""
    date_str = datetime.now().strftime("%B %d, %Y")
    data_line = ""
    keywords_line = ""

    current_section_num = 0
    current_section_title = ""
    current_color = SECTION_COLORS[0]

    # State
    in_table = False
    table_lines = []
    in_idea_block = False
    idea_number = ""
    idea_title = ""
    idea_body_lines = []
    meta_done = False
    header_collected = False

    def flush_table():
        nonlocal in_table, table_lines
        if table_lines:
            t = parse_md_table(table_lines, styles, usable_w, current_color)
            if t:
                story.append(t)
                story.append(Spacer(1, 6))
        in_table = False
        table_lines = []

    def flush_idea():
        nonlocal in_idea_block, idea_number, idea_title, idea_body_lines
        if in_idea_block and idea_title:
            card = parse_idea_block(
                idea_number, idea_title, idea_body_lines,
                styles, usable_w, current_color,
            )
            story.append(card)
        in_idea_block = False
        idea_title = ""
        idea_number = ""
        idea_body_lines = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # ── H1 title ──────────────────────────────────────────────────────
        if line.startswith("# ") and not header_collected:
            title = line[2:].strip()
            # Split "Viral Content Playbook — Niche" into parts
            if " — " in title:
                parts = title.split(" — ", 1)
                title = parts[0].strip()
                niche = parts[1].strip()
            header_collected = True
            i += 1
            continue

        # ── Metadata block ────────────────────────────────────────────────
        if not meta_done and re.match(r'\*\*(Generated|Niche|ICP|Angle|Keywords|Data)\*\*', line):
            m = re.match(r'\*\*(.+?)\*\*[:\s]\s*(.*)', line)
            if m:
                key, val = m.group(1).strip(), m.group(2).strip()
                if "Generated" in key:
                    date_str = val
                elif "Niche" in key:
                    if not niche:
                        niche = val
                elif "ICP" in key:
                    icp_line = val
                elif "Keywords" in key:
                    keywords_line = val
                elif "Data" in key:
                    data_line = val
            i += 1
            continue

        # ── Heads-up / italic note after metadata ─────────────────────────
        if not meta_done and line.startswith("**Heads-up"):
            meta_done = True
            # Inject cover page now that we have all meta
            cover = build_cover(styles, title, niche, date_str, data_line, keywords_line, icp_line)
            story[:0] = cover  # prepend
            story.append(md_to_rl(line, styles["note"]))
            i += 1
            continue

        # ── First --- triggers meta done if not already ───────────────────
        if line.strip() == "---":
            if not meta_done:
                meta_done = True
                cover = build_cover(styles, title, niche, date_str, data_line, keywords_line, icp_line)
                story[:0] = cover
            else:
                flush_idea()
                flush_table()
                story.append(HRFlowable(width="100%", thickness=0.5, color=RULE,
                                         spaceBefore=6, spaceAfter=6))
            i += 1
            continue

        # ── H2 section ────────────────────────────────────────────────────
        if line.startswith("## "):
            flush_idea()
            flush_table()
            raw = line[3:].strip()
            m = re.match(r'(\d+)\.\s+(.*)', raw)
            if m:
                current_section_num = int(m.group(1))
                current_section_title = m.group(2).strip()
                idx = min(current_section_num - 1, len(SECTION_COLORS) - 1)
                current_color = SECTION_COLORS[idx]
            else:
                current_section_title = raw
                current_color = SECTION_COLORS[0]

            story.append(Spacer(1, 10))
            story.append(section_header_block(
                current_section_num, current_section_title, usable_w, current_color,
            ))
            story.append(Spacer(1, 8))
            i += 1
            continue

        # ── H3 subsection ─────────────────────────────────────────────────
        if line.startswith("### "):
            flush_idea()
            flush_table()
            sub = line[4:].strip()
            story.append(Spacer(1, 6))
            story.append(Paragraph(strip_md(sub), styles["subsection_header"]))
            i += 1
            continue

        # ── Table row ─────────────────────────────────────────────────────
        if line.strip().startswith("|"):
            flush_idea()
            if not in_table:
                in_table = True
                table_lines = []
            table_lines.append(line)
            i += 1
            continue
        else:
            if in_table:
                flush_table()

        # ── Numbered idea: "1. **Title**" ─────────────────────────────────
        m = re.match(r'^(\d+)\.\s+\*\*(.+?)\*\*\s*$', line)
        if m:
            flush_idea()
            in_idea_block = True
            idea_number = m.group(1)
            idea_title = m.group(2)
            idea_body_lines = []
            i += 1
            continue

        # ── Continuation lines inside idea block ──────────────────────────
        if in_idea_block:
            if line.strip() == "" and i + 1 < len(lines):
                # A blank line might be within the idea — peek ahead
                next_line = lines[i + 1]
                if re.match(r'^(\d+)\.\s+\*\*', next_line) or next_line.startswith("## ") or next_line.startswith("---"):
                    flush_idea()
                else:
                    idea_body_lines.append(line)
            else:
                idea_body_lines.append(line)
            i += 1
            continue

        # ── Bold standalone paragraph ─────────────────────────────────────
        if line.startswith("**") and line.endswith("**") and len(line) > 4:
            story.append(md_to_rl(line, styles["body_bold"]))
            i += 1
            continue

        # ── Regular paragraph ─────────────────────────────────────────────
        if line.strip():
            story.append(md_to_rl(line, styles["body"]))
            i += 1
            continue

        # ── Blank line ────────────────────────────────────────────────────
        story.append(Spacer(1, 4))
        i += 1

    flush_idea()
    flush_table()

    return story, title, niche, date_str


# ─── Entry Point ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Export viral content report to PDF")
    parser.add_argument("--input",  required=True, help="Path to the .md report file")
    parser.add_argument("--output", default=None,  help="Override output path (optional)")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    md_text = input_path.read_text(encoding="utf-8")

    # Derive output path
    if args.output:
        output_path = Path(args.output)
    else:
        # reports/<YYYY-MM-DD>/<stem>.pdf
        # Stem: viral-content-ideas-<slug>-<date>
        stem = input_path.stem  # e.g. viral-content-ideas-claude-code-2026-04-13
        # Extract date from stem
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})$', stem)
        if date_match:
            date_folder = date_match.group(1)
            slug = stem.replace("viral-content-ideas-", "").replace(f"-{date_folder}", "")
        else:
            date_folder = datetime.now().strftime("%Y-%m-%d")
            slug = stem

        skill_dir = Path(__file__).parent.parent
        output_path = skill_dir / "reports" / date_folder / f"{slug}.pdf"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = make_styles()
    page_w, page_h = LETTER
    margin = 0.65 * inch
    usable_w = page_w - 2 * margin

    # Parse markdown → flowables
    story, title, niche, date_str = parse_markdown(md_text, styles, usable_w)

    # Build doc
    doc = ReportDoc(
        str(output_path),
        title=title,
        niche=niche,
        date_str=date_str,
        pagesize=LETTER,
        topMargin=0.65 * inch,
        bottomMargin=0.55 * inch,
        leftMargin=margin,
        rightMargin=margin,
    )

    doc.build(story)
    print(f"✓ PDF saved → {output_path}")
    return str(output_path)


if __name__ == "__main__":
    main()
