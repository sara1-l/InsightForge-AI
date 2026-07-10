"""Professional InsightForge AI research report PDF exporter (ReportLab Platypus)."""

from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.research_report import ReportContentRead

# Brand palette (matches frontend design-system tokens)
PRIMARY = colors.HexColor("#051F20")
SECONDARY = colors.HexColor("#0B2B26")
SURFACE = colors.HexColor("#163832")
CARD = colors.HexColor("#235347")
ACCENT = colors.HexColor("#8EB69B")
BACKGROUND = colors.HexColor("#DAF1DE")
MUTED = colors.HexColor("#5A7A6E")
LIGHT_CARD = colors.HexColor("#F3F8F4")
BORDER = colors.HexColor("#C5D9CB")
WHITE = colors.white
WARNING = colors.HexColor("#B58A3C")

PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT_MARGIN = 0.7 * inch
RIGHT_MARGIN = 0.7 * inch
TOP_MARGIN = 0.65 * inch
BOTTOM_MARGIN = 0.7 * inch

SUMMARY_SECTION_IDS = {"executive_summary", "abstract", "cover_page"}

SECTION_ICONS: dict[str, str] = {
    "introduction": "◆",
    "background": "◇",
    "related_work": "▣",
    "methodology": "⚙",
    "methodology_comparison": "⚙",
    "key_findings": "★",
    "ai_insights": "✦",
    "objectives": "◎",
    "document_summary": "☰",
    "comparisons": "⇄",
    "recommendations": "→",
    "conclusion": "●",
    "research_gaps": "○",
    "challenges": "▲",
    "future_scope": "▷",
    "executive_summary": "▣",
    "abstract": "▣",
    "references": "※",
    "appendix": "▤",
    "research_trends": "↗",
    "dataset_comparison": "▦",
    "technology_comparison": "⬡",
}


class AccentBar(Flowable):
    def __init__(self, width: float, height: float = 3, color: colors.Color = ACCENT):
        super().__init__()
        self.width = width
        self.height = height
        self.color = color

    def draw(self) -> None:
        self.canv.setFillColor(self.color)
        self.canv.roundRect(0, 0, self.width, self.height, 1.5, fill=1, stroke=0)


class StatCardRow(Flowable):
    def __init__(self, cards: list[tuple[str, str]], width: float, height: float = 56):
        super().__init__()
        self.cards = cards[:4]
        self.width = width
        self._height = height

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = min(self.width, availWidth)
        return self.width, self._height

    def draw(self) -> None:
        n = max(len(self.cards), 1)
        gap = 8
        card_w = (self.width - gap * (n - 1)) / n
        for i, (label, value) in enumerate(self.cards):
            x = i * (card_w + gap)
            self.canv.setFillColor(LIGHT_CARD)
            self.canv.setStrokeColor(BORDER)
            self.canv.setLineWidth(0.6)
            self.canv.roundRect(x, 0, card_w, self._height, 6, fill=1, stroke=1)
            self.canv.setFillColor(ACCENT)
            self.canv.rect(x, self._height - 4, card_w, 4, fill=1, stroke=0)
            self.canv.setFillColor(PRIMARY)
            self.canv.setFont("Helvetica-Bold", 14)
            self.canv.drawCentredString(x + card_w / 2, 20, str(value)[:16])
            self.canv.setFillColor(MUTED)
            self.canv.setFont("Helvetica", 7.5)
            self.canv.drawCentredString(x + card_w / 2, 8, label.upper())


class CoverPage(Flowable):
    """Full first-page cover with InsightForge branding."""

    def __init__(
        self,
        title: str,
        report_type: str,
        meta_line: str,
        stats: list[tuple[str, str]],
        width: float,
        height: float,
    ):
        super().__init__()
        self.title = title
        self.report_type = report_type
        self.meta_line = meta_line
        self.stats = stats
        self._width = width
        self._height = height

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self._width = min(self._width, availWidth)
        # Consume nearly a full frame so the cover stands alone
        self._height = min(self._height, availHeight)
        return self._width, self._height

    def draw(self) -> None:
        c = self.canv
        w, h = self._width, self._height

        # Soft page background tint
        c.setFillColor(colors.HexColor("#F7FBF8"))
        c.roundRect(0, 0, w, h, 0, fill=1, stroke=0)

        # Hero panel
        hero_h = h * 0.42
        c.setFillColor(PRIMARY)
        c.roundRect(0, h - hero_h, w, hero_h, 10, fill=1, stroke=0)
        c.setFillColor(ACCENT)
        c.rect(0, h - hero_h, w, 5, fill=1, stroke=0)

        # Brand mark
        c.setFillColor(ACCENT)
        c.roundRect(w / 2 - 22, h - 48, 44, 28, 6, fill=1, stroke=0)
        c.setFillColor(PRIMARY)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(w / 2, h - 38, "IF")

        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(w / 2, h - 68, "INSIGHTFORGE AI")

        # Title (wrap manually)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 20)
        title_lines = _wrap_canvas_text(self.title, 42)
        y = h - 110
        for line in title_lines[:4]:
            c.drawCentredString(w / 2, y, line)
            y -= 24

        c.setFillColor(BACKGROUND)
        c.setFont("Helvetica", 11)
        c.drawCentredString(w / 2, y - 8, self.report_type)
        c.setFont("Helvetica", 9)
        c.drawCentredString(w / 2, y - 26, self.meta_line)

        # Stats row in lower half
        stats_y = h * 0.28
        n = max(len(self.stats), 1)
        gap = 10
        card_w = (w - gap * (n - 1)) / n
        card_h = 58
        for i, (label, value) in enumerate(self.stats):
            x = i * (card_w + gap)
            c.setFillColor(WHITE)
            c.setStrokeColor(BORDER)
            c.setLineWidth(0.7)
            c.roundRect(x, stats_y, card_w, card_h, 8, fill=1, stroke=1)
            c.setFillColor(ACCENT)
            c.rect(x, stats_y + card_h - 4, card_w, 4, fill=1, stroke=0)
            c.setFillColor(PRIMARY)
            c.setFont("Helvetica-Bold", 15)
            c.drawCentredString(x + card_w / 2, stats_y + 22, str(value)[:14])
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 7.5)
            c.drawCentredString(x + card_w / 2, stats_y + 10, label.upper())

        c.setStrokeColor(ACCENT)
        c.setLineWidth(2)
        c.line(0, 36, w * 0.28, 36)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(0, 18, "Professional AI research export  ·  Ready to share")


def _wrap_canvas_text(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join(current + [word])
        if len(candidate) > width and current:
            lines.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines or [text[:width]]


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle(
            "IF_H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=PRIMARY,
            spaceBefore=10,
            spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "IF_H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=SECONDARY,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "IF_Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=PRIMARY,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
        ),
        "body_left": ParagraphStyle(
            "IF_BodyLeft",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=PRIMARY,
            alignment=TA_LEFT,
            spaceAfter=3,
        ),
        "muted": ParagraphStyle(
            "IF_Muted",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=MUTED,
            spaceAfter=3,
        ),
        "toc": ParagraphStyle(
            "IF_TOC",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=PRIMARY,
        ),
        "ref": ParagraphStyle(
            "IF_Ref",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=PRIMARY,
            leftIndent=14,
            firstLineIndent=-14,
            spaceAfter=5,
        ),
        "note": ParagraphStyle(
            "IF_Note",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#8A6A2E"),
            spaceAfter=3,
        ),
        "table_cell": ParagraphStyle(
            "IF_TableCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=11,
            textColor=PRIMARY,
        ),
        "table_header": ParagraphStyle(
            "IF_TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=WHITE,
        ),
        "card_title": ParagraphStyle(
            "IF_CardTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=PRIMARY,
            spaceAfter=4,
        ),
    }


def _safe(text: str | None) -> str:
    if not text:
        return ""
    return escape(str(text))


def _plain_paragraphs(text: str, style: ParagraphStyle) -> list[Flowable]:
    if not text or not text.strip():
        return [Paragraph("<i>No content available for this section.</i>", style)]

    flowables: list[Flowable] = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        lines = [ln.rstrip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        bullet_lines = [
            ln for ln in lines if re.match(r"^[-*•]\s+", ln) or re.match(r"^\d+[.)]\s+", ln)
        ]
        if bullet_lines and len(bullet_lines) == len(lines):
            items = []
            for ln in bullet_lines:
                cleaned = re.sub(r"^([-*•]|\d+[.)])\s+", "", ln)
                items.append(
                    ListItem(Paragraph(_safe(cleaned), style), leftIndent=10, bulletColor=ACCENT)
                )
            flowables.append(
                ListFlowable(
                    items,
                    bulletType="bullet",
                    start="•",
                    leftIndent=14,
                    spaceBefore=1,
                    spaceAfter=5,
                )
            )
        else:
            joined = " ".join(lines)
            joined = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(joined))
            flowables.append(Paragraph(joined, style))
    return flowables or [Paragraph(_safe(text), style)]


def _section_icon(section_id: str) -> str:
    return SECTION_ICONS.get(section_id, "▸")


def _format_label(value: str | None, fallback: str = "Research Report") -> str:
    if not value:
        return fallback
    return value.replace("_", " ").title()


def _format_date(value: str | datetime | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).strftime("%d %b %Y")
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y")
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).strftime("%d %b %Y")
    except ValueError:
        return str(value)[:16]


def _build_stats_chart(
    document_count: int,
    chunk_count: int,
    reference_count: int,
    section_count: int,
    width: float = 440,
) -> Drawing | None:
    values = [float(document_count), float(chunk_count), float(reference_count), float(section_count)]
    if all(v == 0 for v in values):
        return None

    drawing = Drawing(width, 130)
    chart = VerticalBarChart()
    chart.x = 35
    chart.y = 20
    chart.height = 85
    chart.width = width - 55
    chart.data = [values]
    chart.strokeColor = BORDER
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = max(values) * 1.3 if max(values) else 1
    chart.valueAxis.labels.fontSize = 7
    chart.valueAxis.labels.fillColor = MUTED
    chart.categoryAxis.labels.boxAnchor = "n"
    chart.categoryAxis.labels.fontSize = 8
    chart.categoryAxis.labels.fillColor = PRIMARY
    chart.categoryAxis.categoryNames = ["Documents", "Evidence", "References", "Sections"]
    chart.bars[0].fillColor = ACCENT
    chart.bars[0].strokeColor = CARD
    drawing.add(chart)
    return drawing


def _card(title: str, body: list[Flowable], width: float, accent: colors.Color = ACCENT) -> Table:
    """Simulate a card using a nested table (flows across pages better than custom Flowable)."""
    styles = _styles()
    inner: list[list[Flowable]] = []
    if title:
        inner.append([Paragraph(_safe(title), styles["card_title"])])
    for item in body:
        inner.append([item])
    table = Table(inner, colWidths=[width - 16])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_CARD),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBEFORE", (0, 0), (0, -1), 4, accent),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


class ReportDocTemplate(BaseDocTemplate):
    def __init__(self, buffer: io.BytesIO, generated_on: str, **kwargs: Any):
        self.generated_on = generated_on
        super().__init__(buffer, pagesize=A4, **kwargs)
        frame = Frame(
            LEFT_MARGIN,
            BOTTOM_MARGIN,
            PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN,
            PAGE_HEIGHT - TOP_MARGIN - BOTTOM_MARGIN,
            id="normal",
            showBoundary=0,
        )
        self.addPageTemplates(
            [
                PageTemplate(id="cover", frames=[frame], onPage=self._cover_page),
                PageTemplate(id="body", frames=[frame], onPage=self._body_page),
            ]
        )

    def _cover_page(self, canvas, doc) -> None:  # noqa: ANN001
        canvas.saveState()
        canvas.setFillColor(BACKGROUND)
        canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
        canvas.restoreState()

    def _body_page(self, canvas, doc) -> None:  # noqa: ANN001
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#FAFCFA"))
        canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)

        canvas.setStrokeColor(ACCENT)
        canvas.setLineWidth(2)
        canvas.line(LEFT_MARGIN, PAGE_HEIGHT - 0.38 * inch, PAGE_WIDTH - RIGHT_MARGIN, PAGE_HEIGHT - 0.38 * inch)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(LEFT_MARGIN, PAGE_HEIGHT - 0.3 * inch, "InsightForge AI")
        canvas.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, PAGE_HEIGHT - 0.3 * inch, self.generated_on)

        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(LEFT_MARGIN, 0.48 * inch, PAGE_WIDTH - RIGHT_MARGIN, 0.48 * inch)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(LEFT_MARGIN, 0.28 * inch, f"Generated {self.generated_on}")
        canvas.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, 0.28 * inch, f"Page {doc.page}")
        canvas.restoreState()


def build_research_report_pdf(
    content: ReportContentRead,
    context: dict[str, Any] | None = None,
) -> bytes:
    """Build a production-quality multi-page research report PDF."""
    ctx = context or {}
    styles = _styles()
    content_width = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN

    generated_on = _format_date(ctx.get("generated_at"))
    report_type = _format_label(ctx.get("report_type"))
    citation_style = (ctx.get("citation_style") or "ieee").upper()
    writing_style = _format_label(ctx.get("writing_style"), "Academic")
    quality = ctx.get("quality_report") or {}
    metadata = content.metadata or {}

    documents = metadata.get("documents_analyzed") or []
    if not isinstance(documents, list):
        documents = []

    confidence = str(metadata.get("confidence") or quality.get("confidence") or "—")
    synthesis_notes = metadata.get("synthesis_notes")
    document_count = int(quality.get("document_count") or len(documents) or 0)
    chunk_count = int(quality.get("chunk_count") or 0)
    reference_count = len(content.references)
    section_count = len(content.sections)

    exec_text = content.abstract or ""
    body_sections = []
    for section in content.sections:
        if section.section_id in SUMMARY_SECTION_IDS:
            if section.section_id == "executive_summary" and section.content.strip():
                exec_text = section.content
            elif section.section_id == "abstract" and section.content.strip() and not exec_text:
                exec_text = section.content
            continue
        if section.section_id == "references":
            continue
        body_sections.append(section)

    if not exec_text:
        exec_text = "No executive summary was generated for this report."

    buffer = io.BytesIO()
    doc = ReportDocTemplate(
        buffer,
        generated_on=generated_on,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title=content.title,
        author="InsightForge AI",
    )

    frame_h = PAGE_HEIGHT - TOP_MARGIN - BOTTOM_MARGIN
    story: list[Flowable] = [
        NextPageTemplate("cover"),
        CoverPage(
            title=content.title,
            report_type=report_type,
            meta_line=f"{writing_style}  ·  {citation_style} citations  ·  {generated_on}",
            stats=[
                ("Documents", str(document_count)),
                ("Evidence", str(chunk_count) if chunk_count else "—"),
                ("Sections", str(section_count)),
                ("Confidence", str(confidence)[:12]),
            ],
            width=content_width,
            height=frame_h - 8,
        ),
        NextPageTemplate("body"),
        PageBreak(),
    ]

    # Executive Summary
    story.append(Paragraph("◆  Executive Summary", styles["h1"]))
    story.append(AccentBar(content_width * 0.32, 2.5))
    story.append(Spacer(1, 6))
    story.append(_card("Overview", _plain_paragraphs(exec_text, styles["body"]), content_width))
    story.append(Spacer(1, 10))

    # Statistics
    story.append(Paragraph("◆  Report Statistics", styles["h1"]))
    story.append(AccentBar(content_width * 0.32, 2.5))
    story.append(Spacer(1, 6))
    story.append(
        StatCardRow(
            [
                ("Documents", str(document_count)),
                ("References", str(reference_count)),
                ("Findings", str(len(body_sections))),
                ("Confidence", str(confidence)[:12]),
            ],
            width=content_width,
        )
    )
    chart = _build_stats_chart(
        document_count, chunk_count, reference_count, section_count, width=content_width
    )
    if chart is not None:
        story.append(Spacer(1, 8))
        story.append(chart)
    story.append(Spacer(1, 8))

    # Document Overview
    story.append(Paragraph("◆  Document Overview", styles["h1"]))
    story.append(AccentBar(content_width * 0.32, 2.5))
    story.append(Spacer(1, 6))
    if documents:
        rows = [
            [
                Paragraph("#", styles["table_header"]),
                Paragraph("Document Title", styles["table_header"]),
                Paragraph("Role", styles["table_header"]),
            ]
        ]
        for idx, title in enumerate(documents, start=1):
            rows.append(
                [
                    Paragraph(str(idx), styles["table_cell"]),
                    Paragraph(_safe(str(title)), styles["table_cell"]),
                    Paragraph("Source corpus", styles["table_cell"]),
                ]
            )
        overview = Table(rows, colWidths=[0.4 * inch, content_width - 1.55 * inch, 1.15 * inch])
        overview.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SURFACE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_CARD]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(overview)
    else:
        story.append(Paragraph("No source documents were recorded for this report.", styles["muted"]))
    story.append(Spacer(1, 8))

    # TOC
    if len(body_sections) >= 2:
        story.append(Paragraph("◆  Table of Contents", styles["h1"]))
        story.append(AccentBar(content_width * 0.32, 2.5))
        story.append(Spacer(1, 4))
        toc_rows = []
        for i, section in enumerate(body_sections, start=1):
            icon = _section_icon(section.section_id)
            toc_rows.append(
                [
                    Paragraph(f"{i}.", styles["toc"]),
                    Paragraph(f"{icon}  {_safe(section.title)}", styles["toc"]),
                ]
            )
        if content.references:
            toc_rows.append(
                [
                    Paragraph(f"{len(body_sections) + 1}.", styles["toc"]),
                    Paragraph("※  References", styles["toc"]),
                ]
            )
        toc = Table(toc_rows, colWidths=[0.35 * inch, content_width - 0.35 * inch])
        toc.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ("LINEBELOW", (0, 0), (-1, -2), 0.3, BORDER),
                ]
            )
        )
        story.append(toc)
        story.append(PageBreak())

    # AI Findings
    story.append(Paragraph("◆  AI Findings", styles["h1"]))
    story.append(AccentBar(content_width * 0.32, 2.5))
    story.append(Spacer(1, 4))

    for section in body_sections:
        icon = _section_icon(section.section_id)
        block: list[Flowable] = [
            Paragraph(f"{icon}  {_safe(section.title)}", styles["h2"]),
            AccentBar(1.1 * inch, 2, ACCENT),
            Spacer(1, 3),
        ]
        block.extend(_plain_paragraphs(section.content, styles["body"]))
        if section.cited_documents:
            cites = ", ".join(str(d) for d in section.cited_documents[:8])
            block.append(Paragraph(f"<b>Cited documents:</b> {_safe(cites)}", styles["muted"]))
        if section.disagreement_note:
            block.append(Spacer(1, 3))
            block.append(
                _card(
                    "Cross-document note",
                    [Paragraph(_safe(section.disagreement_note), styles["note"])],
                    content_width,
                    accent=WARNING,
                )
            )
        story.append(KeepTogether(block))
        story.append(Spacer(1, 6))

    # Cross-document Insights
    disagreement_notes = [
        (section.title, section.disagreement_note)
        for section in content.sections
        if section.disagreement_note
    ]
    if synthesis_notes or disagreement_notes:
        story.append(Spacer(1, 4))
        story.append(Paragraph("◆  Cross-document Insights", styles["h1"]))
        story.append(AccentBar(content_width * 0.32, 2.5))
        story.append(Spacer(1, 6))
        insight_parts: list[Flowable] = []
        if synthesis_notes:
            insight_parts.extend(_plain_paragraphs(str(synthesis_notes), styles["body"]))
        for title, note in disagreement_notes:
            insight_parts.append(Paragraph(f"<b>{_safe(title)}</b>", styles["body_left"]))
            insight_parts.append(Paragraph(_safe(note), styles["note"]))
        story.append(_card("Synthesis", insight_parts, content_width))

    warnings = quality.get("warnings") if isinstance(quality, dict) else None
    if warnings:
        story.append(Spacer(1, 8))
        warn_parts = [Paragraph(_safe(str(w)), styles["note"]) for w in list(warnings)[:8]]
        story.append(_card("Quality notes", warn_parts, content_width, accent=WARNING))

    # References
    if content.references:
        story.append(PageBreak())
        story.append(Paragraph("※  References &amp; Citations", styles["h1"]))
        story.append(AccentBar(content_width * 0.32, 2.5))
        story.append(Spacer(1, 6))
        story.append(
            Paragraph(
                f"{len(content.references)} sources  ·  Style: {citation_style}",
                styles["muted"],
            )
        )
        story.append(Spacer(1, 4))
        for ref in content.references:
            label = ref.formatted or ref.document_title or ref.key
            story.append(Paragraph(_safe(label), styles["ref"]))

    doc.build(story)
    return buffer.getvalue()
