"""Executive Intelligence Report DOCX for Project Insights.

Card-like tables, theme chips, and structured sections — not a plain text dump.
Distinct from the research-report DOCX exporter.
"""

from __future__ import annotations

import io
from collections import Counter
from datetime import datetime, timezone
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from app.schemas.project_intelligence import (
    ProjectIntelligenceSnapshot,
    Recommendation,
    TrendItem,
)

# Brand RGB (matches frontend tokens)
PRIMARY = RGBColor(0x05, 0x1F, 0x20)
SECONDARY = RGBColor(0x0B, 0x2B, 0x26)
ACCENT = RGBColor(0x8E, 0xB6, 0x9B)
MUTED = RGBColor(0x5A, 0x7A, 0x6E)
SUCCESS = RGBColor(0x3E, 0x7A, 0x60)
WARNING = RGBColor(0xB5, 0x8A, 0x3C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_CARD = "F3F8F4"
BORDER = "C5D9CB"
PRIMARY_HEX = "051F20"
ACCENT_HEX = "8EB69B"
SUCCESS_HEX = "E8F3EC"
WARNING_HEX = "FBF6EB"
CARD_HEX = "235347"


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), hex_color)
    shading.set(qn("w:val"), "clear")
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_borders(cell, color: str = BORDER, size: str = "6") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)
        borders.append(element)
    tc_pr.append(borders)


def _add_left_accent(cell, hex_color: str = ACCENT_HEX) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    left = borders.find(qn("w:left"))
    if left is None:
        left = OxmlElement("w:left")
        borders.append(left)
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "48")
    left.set(qn("w:color"), hex_color)


def _run(paragraph, text: str, *, bold: bool = False, size: float = 10, color: RGBColor = PRIMARY):
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = "Calibri"
    return run


def _heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    _run(p, text, bold=True, size=16 if level == 1 else 13, color=PRIMARY)


def _muted(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    _run(p, text, size=9, color=MUTED)


def _card(doc: Document, title: str, body: str, *, badge: str | None = None, accent: str = ACCENT_HEX) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.autofit = True
    cell = table.rows[0].cells[0]
    _set_cell_shading(cell, "FFFFFF")
    _set_cell_borders(cell)
    _add_left_accent(cell, accent)

    cell.paragraphs[0].clear()
    title_p = cell.paragraphs[0]
    title_p.paragraph_format.space_after = Pt(2)
    _run(title_p, f"●  {title}", bold=True, size=11, color=PRIMARY)
    if badge:
        _run(title_p, f"    [{badge.upper()}]", bold=True, size=8, color=SUCCESS)

    body_p = cell.add_paragraph()
    body_p.paragraph_format.space_after = Pt(2)
    _run(body_p, body, size=10, color=SECONDARY)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def _chip_paragraph(doc: Document, labels: list[str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    for i, label in enumerate(labels):
        prefix = "" if i == 0 else "   "
        _run(p, f"{prefix}[{label}]", bold=True, size=9, color=SECONDARY)


def _metric_row(doc: Document, cards: list[tuple[str, str]]) -> None:
    table = doc.add_table(rows=2, cols=len(cards))
    table.autofit = True
    for i, (label, value) in enumerate(cards):
        top = table.rows[0].cells[i]
        bottom = table.rows[1].cells[i]
        _set_cell_shading(top, LIGHT_CARD)
        _set_cell_shading(bottom, LIGHT_CARD)
        _set_cell_borders(top)
        _set_cell_borders(bottom)
        top.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        bottom.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _run(top.paragraphs[0], value, bold=True, size=16, color=PRIMARY)
        _run(bottom.paragraphs[0], label.upper(), bold=True, size=8, color=MUTED)
    doc.add_paragraph().paragraph_format.space_after = Pt(8)


def _simple_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.autofit = True
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        _set_cell_shading(cell, PRIMARY_HEX)
        _set_cell_borders(cell, PRIMARY_HEX)
        cell.paragraphs[0].clear()
        _run(cell.paragraphs[0], header, bold=True, size=9, color=WHITE)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, value in enumerate(row):
            cell = table.rows[r_idx].cells[c_idx]
            shade = LIGHT_CARD if r_idx % 2 == 0 else "FFFFFF"
            _set_cell_shading(cell, shade)
            _set_cell_borders(cell)
            cell.paragraphs[0].clear()
            _run(cell.paragraphs[0], value, size=9, color=PRIMARY)
    doc.add_paragraph().paragraph_format.space_after = Pt(8)


def _theme_chips(snapshot: ProjectIntelligenceSnapshot) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()

    def add(items: list[TrendItem] | list[str], limit: int = 12) -> None:
        for item in items:
            name = item if isinstance(item, str) else item.name
            key = name.strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            names.append(name.strip())
            if len(names) >= limit:
                return

    if snapshot.trends:
        add(snapshot.trends.emerging_areas, 8)
        add(snapshot.trends.common_topics, 10)
    add(snapshot.top_concepts, 10)
    add(snapshot.top_technologies, 8)
    return names[:16]


def _all_recommendations(snapshot: ProjectIntelligenceSnapshot) -> list[tuple[str, Recommendation]]:
    if not snapshot.recommendations:
        return []
    recs = snapshot.recommendations
    buckets = [
        ("Future Research", recs.future_research_directions),
        ("Suggested Experiments", recs.suggested_experiments),
        ("Related Topics", recs.related_topics),
        ("Recommended Papers", recs.recommended_papers),
        ("Learning Roadmap", recs.learning_roadmap),
    ]
    out: list[tuple[str, Recommendation]] = []
    for label, items in buckets:
        for item in items:
            out.append((label, item))
    return out


def _document_contributions(snapshot: ProjectIntelligenceSnapshot) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    buckets: list[list[TrendItem]] = []
    if snapshot.trends:
        buckets.extend(
            [
                snapshot.trends.common_topics,
                snapshot.trends.algorithms,
                snapshot.trends.technologies,
                snapshot.trends.datasets,
                snapshot.trends.emerging_areas,
            ]
        )
    buckets.extend(
        [snapshot.top_technologies, snapshot.top_algorithms, snapshot.top_concepts]
    )
    for items in buckets:
        for item in items:
            for title in item.document_titles:
                if title:
                    counter[title] += 1
    if snapshot.synthesis:
        for title in snapshot.synthesis.documents_analyzed:
            if title and title not in counter:
                counter[title] = 1
    return sorted(counter.items(), key=lambda pair: (-pair[1], pair[0].lower()))


def _trend_bars(doc: Document, title: str, items: list[TrendItem], limit: int = 8) -> None:
    data = [item for item in items if item.count > 0][:limit]
    if not data:
        return
    _heading(doc, title, level=2)
    max_count = max(item.count for item in data) or 1
    rows = []
    for item in data:
        bar_len = max(1, int((item.count / max_count) * 16))
        bar = "█" * bar_len + "░" * (16 - bar_len)
        rows.append([item.name[:48], str(item.count), bar])
    _simple_table(doc, ["Item", "Count", "Distribution"], rows)


def build_executive_insights_docx(
    snapshot: ProjectIntelligenceSnapshot,
    project_name: str = "Research Project",
    generated_at: datetime | None = None,
) -> bytes:
    generated_at = generated_at or datetime.now(timezone.utc)
    doc = Document()

    section = doc.sections[0]
    section.top_margin = Cm(1.6)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)

    # —— Cover ——
    brand = doc.add_paragraph()
    brand.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _run(brand, "INSIGHTFORGE AI", bold=True, size=12, color=ACCENT)

    kicker = doc.add_paragraph()
    _run(kicker, "EXECUTIVE INTELLIGENCE REPORT", bold=True, size=10, color=MUTED)

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(8)
    _run(title, project_name, bold=True, size=26, color=PRIMARY)

    meta = doc.add_paragraph()
    confidence = snapshot.synthesis.confidence if snapshot.synthesis else "n/a"
    _run(
        meta,
        f"Generated {generated_at.strftime('%d %b %Y · %H:%M UTC')}  |  Confidence: {confidence.upper()}",
        size=10,
        color=MUTED,
    )

    theme_count = len(_theme_chips(snapshot))
    rec_count = len(_all_recommendations(snapshot))
    contradiction_count = 0
    if snapshot.gaps:
        contradiction_count += len(snapshot.gaps.contradictory_findings)
    if snapshot.synthesis:
        contradiction_count += len(snapshot.synthesis.disagreements)

    doc.add_paragraph()
    _heading(doc, "Project Summary", level=1)
    _metric_row(
        doc,
        [
            ("Documents", str(snapshot.document_count)),
            ("Themes", str(theme_count)),
            ("Contradictions", str(contradiction_count)),
            ("Recommendations", str(rec_count)),
        ],
    )

    # —— Executive Snapshot ——
    _heading(doc, "Executive Snapshot", level=1)
    if snapshot.synthesis:
        syn = snapshot.synthesis
        _card(doc, "Executive Summary", syn.executive_summary, badge=syn.confidence)
        if syn.overall_conclusion:
            _card(doc, "Overall Conclusion", syn.overall_conclusion, accent=CARD_HEX)
        if syn.important_numbers:
            _card(
                doc,
                "Key Metrics & Figures",
                "  ·  ".join(syn.important_numbers[:8]),
                accent=SUCCESS_HEX,
            )
        note = f"Overall confidence: {syn.confidence.upper()}"
        if syn.low_confidence:
            note += " — flagged as low confidence."
        _muted(doc, note)
    else:
        _muted(doc, "No synthesis available for this project yet.")

    # —— Key Insights ——
    _heading(doc, "Key Insights", level=1)
    findings = snapshot.synthesis.key_findings if snapshot.synthesis else []
    if findings:
        for i, finding in enumerate(findings[:10], start=1):
            _card(doc, f"Insight {i}", finding)
    else:
        _muted(doc, "No key insights recorded.")

    # —— Consensus ——
    _heading(doc, "Consensus", level=1)
    consensus = snapshot.synthesis.consensus if snapshot.synthesis else []
    if consensus:
        for item in consensus[:10]:
            _card(doc, "Aligned finding", item, badge="Consensus", accent=SUCCESS_HEX)
    else:
        _muted(doc, "No explicit consensus points identified.")

    # —— Contradictions ——
    _heading(doc, "Contradictions & Disagreements", level=1)
    contradiction_items: list[tuple[str, str, str | None]] = []
    if snapshot.synthesis:
        for item in snapshot.synthesis.disagreements:
            contradiction_items.append(("Disagreement", item, None))
    if snapshot.gaps:
        for gap in snapshot.gaps.contradictory_findings:
            contradiction_items.append((gap.topic, gap.description, gap.confidence))
    if contradiction_items:
        for title_text, body, conf in contradiction_items[:12]:
            _card(doc, title_text, body, badge=conf, accent="B58A3C")
    else:
        _muted(doc, "No material contradictions detected.")

    if snapshot.gaps and (snapshot.gaps.missing_topics or snapshot.gaps.weakly_studied_areas):
        _heading(doc, "Research Gaps", level=1)
        for gap in (snapshot.gaps.missing_topics + snapshot.gaps.weakly_studied_areas)[:8]:
            _card(
                doc,
                f"{gap.gap_type.replace('_', ' ').title()}: {gap.topic}",
                gap.description,
                badge=gap.confidence,
                accent="5A7A6E",
            )

    # —— Emerging Themes ——
    _heading(doc, "Emerging Themes", level=1)
    chips = _theme_chips(snapshot)
    if chips:
        _chip_paragraph(doc, chips)
    else:
        _muted(doc, "No emerging themes available.")

    if snapshot.trends:
        _trend_bars(doc, "Topic frequency", snapshot.trends.common_topics)

    # —— AI Recommendations ——
    _heading(doc, "AI Recommendations", level=1)
    recommendations = _all_recommendations(snapshot)
    if recommendations:
        for category, rec in recommendations[:12]:
            body = rec.description
            if rec.rationale:
                body = f"{rec.description}\n\nRationale: {rec.rationale}"
            _card(
                doc,
                f"{category}: {rec.title}",
                body,
                badge=rec.confidence,
                accent=CARD_HEX,
            )
    else:
        _muted(doc, "No recommendations generated.")

    # —— Statistics ——
    _heading(doc, "Statistics Dashboard", level=1)
    tech = snapshot.top_technologies or (snapshot.trends.technologies if snapshot.trends else [])
    algo = snapshot.top_algorithms or (snapshot.trends.algorithms if snapshot.trends else [])
    concepts = snapshot.top_concepts
    stats_rows = [
        ["Documents analyzed", str(snapshot.document_count)],
        ["Technologies tracked", str(len(tech))],
        ["Algorithms tracked", str(len(algo))],
        ["Concepts tracked", str(len(concepts))],
    ]
    if snapshot.trends:
        stats_rows.extend(
            [
                ["Common topics", str(len(snapshot.trends.common_topics))],
                ["Emerging areas", str(len(snapshot.trends.emerging_areas))],
                ["Datasets mentioned", str(len(snapshot.trends.datasets))],
                ["Limitations noted", str(len(snapshot.trends.limitations))],
            ]
        )
    _simple_table(doc, ["Metric", "Value"], stats_rows)
    if tech:
        _trend_bars(doc, "Top technologies", tech, limit=6)
    if algo:
        _trend_bars(doc, "Top algorithms", algo, limit=6)

    # —— Confidence ——
    _heading(doc, "Confidence Indicators", level=1)
    conf_rows = [
        [
            "Overall synthesis",
            (snapshot.synthesis.confidence if snapshot.synthesis else "n/a").upper(),
            (
                "Low-confidence flag set"
                if snapshot.synthesis and snapshot.synthesis.low_confidence
                else "Within expected reliability band"
            ),
        ]
    ]
    if snapshot.gaps:
        conf_rows.append(
            [
                "Gap analysis",
                "LOW" if snapshot.gaps.low_confidence else "OK",
                f"{len(snapshot.gaps.contradictory_findings)} contradictions · "
                f"{len(snapshot.gaps.missing_topics)} missing topics",
            ]
        )
    if snapshot.recommendations:
        conf_rows.append(
            [
                "Recommendations",
                "LOW" if snapshot.recommendations.low_confidence else "OK",
                f"{len(_all_recommendations(snapshot))} actionable items",
            ]
        )
    _simple_table(doc, ["Signal", "Level", "Notes"], conf_rows)

    # —— Document contributions ——
    _heading(doc, "Document Contribution Summary", level=1)
    contributions = _document_contributions(snapshot)
    if not contributions and snapshot.synthesis:
        contributions = [(title, 1) for title in snapshot.synthesis.documents_analyzed]
    if contributions:
        max_count = max(count for _, count in contributions) or 1
        rows = [
            [
                str(idx),
                title[:70],
                str(count),
                f"{(count / max_count) * 100:.0f}%",
            ]
            for idx, (title, count) in enumerate(contributions[:20], start=1)
        ]
        _simple_table(doc, ["#", "Document", "Signals", "Share"], rows)
    else:
        _muted(doc, "Document contribution data is unavailable.")

    footer = doc.add_paragraph()
    footer.paragraph_format.space_before = Pt(18)
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(
        footer,
        f"InsightForge AI · Executive Intelligence Report · {project_name} · "
        f"{generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
        size=8,
        color=MUTED,
    )

    # Page numbers in footer
    footer_section = section.footer
    footer_para = footer_section.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(footer_para, "Page ", size=8, color=MUTED)
    _add_page_number_field(footer_para)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "

    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_char_begin)
    run._r.append(instr)
    run._r.append(fld_char_end)
    run.font.size = Pt(8)
    run.font.color.rgb = MUTED
