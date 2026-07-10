"""Executive Intelligence Report PDF for Project Insights (ReportLab).

Distinct from the research-report exporter: card-based BI layout with
snapshot metrics, theme chips, consensus/contradiction panels, and charts.
"""

from __future__ import annotations

import io
from collections import Counter
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.project_intelligence import (
    ProjectIntelligenceSnapshot,
    Recommendation,
    TrendItem,
)

# Brand palette (frontend design-system tokens)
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
WARNING_BG = colors.HexColor("#FBF6EB")
SUCCESS = colors.HexColor("#3E7A60")
SUCCESS_BG = colors.HexColor("#E8F3EC")
DESTRUCTIVE = colors.HexColor("#9D3C35")
DESTRUCTIVE_BG = colors.HexColor("#F8ECEB")
PAGE_TINT = colors.HexColor("#F7FBF8")

PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT_MARGIN = 0.65 * inch
RIGHT_MARGIN = 0.65 * inch
TOP_MARGIN = 0.6 * inch
BOTTOM_MARGIN = 0.7 * inch
CONTENT_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN


def _safe(text: Any, limit: int | None = None) -> str:
    value = escape(str(text or "").strip())
    if limit and len(value) > limit:
        return value[: limit - 1] + "…"
    return value


def _confidence_color(level: str | None) -> colors.Color:
    normalized = (level or "").strip().lower()
    if normalized in {"high", "strong"}:
        return SUCCESS
    if normalized in {"low", "weak"}:
        return DESTRUCTIVE
    return WARNING


def _confidence_bg(level: str | None) -> colors.Color:
    normalized = (level or "").strip().lower()
    if normalized in {"high", "strong"}:
        return SUCCESS_BG
    if normalized in {"low", "weak"}:
        return DESTRUCTIVE_BG
    return WARNING_BG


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


class AccentRule(Flowable):
    def __init__(self, width: float, height: float = 3, color: colors.Color = ACCENT):
        super().__init__()
        self.width = width
        self.height = height
        self.color = color

    def draw(self) -> None:
        self.canv.setFillColor(self.color)
        self.canv.roundRect(0, 0, self.width, self.height, 1.5, fill=1, stroke=0)


class MetricCardRow(Flowable):
    """Four compact KPI cards for the executive dashboard."""

    def __init__(self, cards: list[tuple[str, str]], width: float, height: float = 62):
        super().__init__()
        self.cards = cards[:4]
        self.width = width
        self._height = height

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = min(self.width, availWidth)
        return self.width, self._height

    def draw(self) -> None:
        n = max(len(self.cards), 1)
        gap = 10
        card_w = (self.width - gap * (n - 1)) / n
        for i, (label, value) in enumerate(self.cards):
            x = i * (card_w + gap)
            self.canv.setFillColor(WHITE)
            self.canv.setStrokeColor(BORDER)
            self.canv.setLineWidth(0.7)
            self.canv.roundRect(x, 0, card_w, self._height, 8, fill=1, stroke=1)
            self.canv.setFillColor(ACCENT)
            self.canv.roundRect(x, self._height - 5, card_w, 5, 2, fill=1, stroke=0)
            self.canv.setFillColor(PRIMARY)
            self.canv.setFont("Helvetica-Bold", 16)
            self.canv.drawCentredString(x + card_w / 2, 24, str(value)[:18])
            self.canv.setFillColor(MUTED)
            self.canv.setFont("Helvetica", 8)
            self.canv.drawCentredString(x + card_w / 2, 10, label.upper()[:22])


class InsightCard(Flowable):
    """Single insight / consensus / contradiction card."""

    def __init__(
        self,
        title: str,
        body: str,
        width: float,
        accent: colors.Color = ACCENT,
        badge: str | None = None,
        badge_bg: colors.Color | None = None,
        badge_fg: colors.Color | None = None,
        icon: str = "●",
    ):
        super().__init__()
        self.title = title
        self.body = body
        self.width = width
        self.accent = accent
        self.badge = badge
        self.badge_bg = badge_bg or LIGHT_CARD
        self.badge_fg = badge_fg or PRIMARY
        self.icon = icon
        self._height = 72

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = min(self.width, availWidth)
        # Approximate height from body length
        lines = max(2, (len(self.body) // 90) + 1)
        self._height = 36 + lines * 12
        return self.width, self._height

    def draw(self) -> None:
        h = self._height
        self.canv.setFillColor(WHITE)
        self.canv.setStrokeColor(BORDER)
        self.canv.setLineWidth(0.6)
        self.canv.roundRect(0, 0, self.width, h, 8, fill=1, stroke=1)
        self.canv.setFillColor(self.accent)
        self.canv.rect(0, 0, 4, h, fill=1, stroke=0)

        self.canv.setFillColor(self.accent)
        self.canv.setFont("Helvetica-Bold", 10)
        self.canv.drawString(14, h - 16, self.icon)

        self.canv.setFillColor(PRIMARY)
        self.canv.setFont("Helvetica-Bold", 9)
        self.canv.drawString(28, h - 16, self.title[:70])

        if self.badge:
            badge_w = min(72, 10 + len(self.badge) * 5.2)
            bx = self.width - badge_w - 10
            self.canv.setFillColor(self.badge_bg)
            self.canv.roundRect(bx, h - 20, badge_w, 14, 4, fill=1, stroke=0)
            self.canv.setFillColor(self.badge_fg)
            self.canv.setFont("Helvetica-Bold", 7)
            self.canv.drawCentredString(bx + badge_w / 2, h - 16, self.badge.upper()[:12])

        self.canv.setFillColor(MUTED)
        self.canv.setFont("Helvetica", 8.5)
        text = self.body[:420]
        y = h - 32
        max_chars = max(int(self.width / 6.2), 40)
        while text and y > 10:
            chunk = text[:max_chars]
            if len(text) > max_chars:
                split = chunk.rfind(" ")
                if split > 20:
                    chunk = chunk[:split]
            self.canv.drawString(14, y, chunk)
            text = text[len(chunk) :].lstrip()
            y -= 11


class ChipRow(Flowable):
    """Tag chips for emerging themes."""

    def __init__(self, labels: list[str], width: float):
        super().__init__()
        self.labels = labels
        self.width = width
        self._height = 28

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = min(self.width, availWidth)
        # Estimate rows
        x = 0.0
        rows = 1
        for label in self.labels:
            chip_w = min(8 + len(label) * 5.4, self.width)
            if x + chip_w > self.width and x > 0:
                rows += 1
                x = 0
            x += chip_w + 6
        self._height = rows * 24 + 4
        return self.width, self._height

    def draw(self) -> None:
        x = 0.0
        y = self._height - 22
        for label in self.labels:
            text = label[:28]
            chip_w = min(10 + len(text) * 5.4, self.width)
            if x + chip_w > self.width and x > 0:
                x = 0
                y -= 24
            self.canv.setFillColor(BACKGROUND)
            self.canv.setStrokeColor(ACCENT)
            self.canv.setLineWidth(0.6)
            self.canv.roundRect(x, y, chip_w, 18, 9, fill=1, stroke=1)
            self.canv.setFillColor(SECONDARY)
            self.canv.setFont("Helvetica-Bold", 7.5)
            self.canv.drawCentredString(x + chip_w / 2, y + 5.5, text)
            x += chip_w + 6


class SectionHeader(Flowable):
    def __init__(self, title: str, subtitle: str | None, width: float, icon: str = "▣"):
        super().__init__()
        self.title = title
        self.subtitle = subtitle
        self.width = width
        self.icon = icon
        self._height = 36 if subtitle else 26

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = min(self.width, availWidth)
        return self.width, self._height

    def draw(self) -> None:
        self.canv.setFillColor(ACCENT)
        self.canv.setFont("Helvetica-Bold", 11)
        self.canv.drawString(0, self._height - 14, self.icon)
        self.canv.setFillColor(PRIMARY)
        self.canv.setFont("Helvetica-Bold", 13)
        self.canv.drawString(16, self._height - 14, self.title)
        self.canv.setStrokeColor(BORDER)
        self.canv.setLineWidth(0.8)
        self.canv.line(0, 4, self.width, 4)
        if self.subtitle:
            self.canv.setFillColor(MUTED)
            self.canv.setFont("Helvetica", 8)
            self.canv.drawString(16, self._height - 26, self.subtitle[:110])


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_brand": ParagraphStyle(
            "cover_brand",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=ACCENT,
            tracking=1.5,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "cover_kicker": ParagraphStyle(
            "cover_kicker",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=BACKGROUND,
            alignment=TA_LEFT,
            spaceAfter=8,
        ),
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=WHITE,
            alignment=TA_LEFT,
            spaceAfter=10,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=15,
            textColor=BACKGROUND,
            alignment=TA_LEFT,
        ),
        "h2": ParagraphStyle(
            "ei_h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=PRIMARY,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "body": ParagraphStyle(
            "ei_body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=PRIMARY,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "muted": ParagraphStyle(
            "ei_muted",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=MUTED,
        ),
        "card_title": ParagraphStyle(
            "ei_card_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=PRIMARY,
            spaceAfter=4,
        ),
        "card_body": ParagraphStyle(
            "ei_card_body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=SECONDARY,
        ),
        "table_cell": ParagraphStyle(
            "ei_table_cell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=PRIMARY,
        ),
        "table_header": ParagraphStyle(
            "ei_table_header",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=WHITE,
        ),
        "footer": ParagraphStyle(
            "ei_footer",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def _hex(color: colors.Color) -> str:
    raw = color.hexval().lower().replace("0x", "")
    return raw.zfill(6)


def _card_table(
    title: str,
    body: str,
    width: float,
    styles: dict[str, ParagraphStyle],
    accent: colors.Color = ACCENT,
    badge: str | None = None,
) -> Table:
    header_bits = [Paragraph(f"<font color='#235347'>●</font>  {_safe(title)}", styles["card_title"])]
    if badge:
        header_bits.append(
            Paragraph(
                f"<font color='#{_hex(_confidence_color(badge))}'><b>{_safe(badge).upper()}</b></font>",
                styles["muted"],
            )
        )
    header = Table(
        [header_bits if badge else [header_bits[0]]],
        colWidths=[width - 24] if not badge else [width - 90, 66],
    )
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (-1, 0), (-1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    inner = Table(
        [[header], [Paragraph(_safe(body), styles["card_body"])]],
        colWidths=[width - 24],
    )
    inner.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    outer = Table([[inner]], colWidths=[width])
    outer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LINEBEFORE", (0, 0), (0, 0), 4, accent),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return outer


def _build_bar_chart(
    items: list[TrendItem],
    width: float = 440,
    height: float = 150,
    title: str = "",
) -> Drawing | None:
    data_items = [item for item in items if item.count > 0][:8]
    if not data_items:
        return None
    data_items = list(reversed(data_items))
    drawing = Drawing(width, height + (18 if title else 0))
    if title:
        drawing.add(
            String(0, height + 4, title, fontName="Helvetica-Bold", fontSize=9, fillColor=PRIMARY)
        )
    chart = HorizontalBarChart()
    chart.x = 110
    chart.y = 10
    chart.height = height - 20
    chart.width = width - 130
    chart.data = [[item.count for item in data_items]]
    chart.categoryAxis.categoryNames = [
        (item.name[:22] + "…") if len(item.name) > 22 else item.name for item in data_items
    ]
    chart.categoryAxis.labels.fontName = "Helvetica"
    chart.categoryAxis.labels.fontSize = 7
    chart.categoryAxis.labels.fillColor = MUTED
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = max(item.count for item in data_items) + 1
    chart.valueAxis.labels.fontSize = 7
    chart.valueAxis.labels.fillColor = MUTED
    chart.bars[0].fillColor = ACCENT
    chart.bars[0].strokeColor = CARD
    chart.bars[0].strokeWidth = 0.4
    drawing.add(chart)
    return drawing


def _build_vertical_chart(items: list[TrendItem], width: float = 440, height: float = 140) -> Drawing | None:
    data_items = [item for item in items if item.count > 0][:6]
    if not data_items:
        return None
    drawing = Drawing(width, height)
    chart = VerticalBarChart()
    chart.x = 30
    chart.y = 25
    chart.height = height - 40
    chart.width = width - 50
    chart.data = [[item.count for item in data_items]]
    chart.categoryAxis.categoryNames = [
        (item.name[:12] + "…") if len(item.name) > 12 else item.name for item in data_items
    ]
    chart.categoryAxis.labels.angle = 25
    chart.categoryAxis.labels.fontSize = 6.5
    chart.categoryAxis.labels.fillColor = MUTED
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = max(item.count for item in data_items) + 1
    chart.valueAxis.labels.fontSize = 7
    chart.bars[0].fillColor = CARD
    chart.bars[0].strokeColor = ACCENT
    drawing.add(chart)
    return drawing


def _footer_canvas(project_name: str, generated_at: datetime, confidence: str):
    def _draw(canvas, doc) -> None:  # noqa: ANN001
        canvas.saveState()
        page = canvas.getPageNumber()
        if page > 1:
            canvas.setFillColor(PAGE_TINT)
            canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
            canvas.setStrokeColor(BORDER)
            canvas.setLineWidth(0.5)
            canvas.line(LEFT_MARGIN, BOTTOM_MARGIN - 12, PAGE_WIDTH - RIGHT_MARGIN, BOTTOM_MARGIN - 12)
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica", 7.5)
            stamp = generated_at.strftime("%Y-%m-%d %H:%M UTC")
            left = f"InsightForge AI · {project_name[:40]}"
            mid = f"Confidence: {confidence or 'n/a'}"
            right = f"Page {page}"
            canvas.drawString(LEFT_MARGIN, BOTTOM_MARGIN - 26, left)
            canvas.drawCentredString(PAGE_WIDTH / 2, BOTTOM_MARGIN - 26, mid)
            canvas.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, BOTTOM_MARGIN - 26, right)
            canvas.setFillColor(ACCENT)
            canvas.rect(0, PAGE_HEIGHT - 8, PAGE_WIDTH, 8, fill=1, stroke=0)
            meta = f"Generated {stamp}"
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica", 7)
            canvas.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, PAGE_HEIGHT - 22, meta)
        canvas.restoreState()

    return _draw


def _cover_page(
    story: list,
    styles: dict[str, ParagraphStyle],
    project_name: str,
    snapshot: ProjectIntelligenceSnapshot,
    generated_at: datetime,
) -> None:
    confidence = snapshot.synthesis.confidence if snapshot.synthesis else "—"
    theme_count = len(_theme_chips(snapshot))
    rec_count = len(_all_recommendations(snapshot))
    contradiction_count = 0
    if snapshot.gaps:
        contradiction_count += len(snapshot.gaps.contradictory_findings)
    if snapshot.synthesis:
        contradiction_count += len(snapshot.synthesis.disagreements)

    # Dark hero block via nested table
    hero_inner = [
        [Paragraph("INSIGHTFORGE AI", styles["cover_brand"])],
        [Paragraph("EXECUTIVE INTELLIGENCE REPORT", styles["cover_kicker"])],
        [Paragraph(_safe(project_name, 90), styles["cover_title"])],
        [
            Paragraph(
                "Cross-document synthesis · Consensus &amp; contradictions · "
                "Emerging themes · AI recommendations",
                styles["cover_sub"],
            )
        ],
        [Spacer(1, 10)],
        [
            Paragraph(
                f"<font color='#8EB69B'><b>Generated</b></font>  "
                f"{generated_at.strftime('%d %b %Y · %H:%M UTC')}  &nbsp;&nbsp;|&nbsp;&nbsp;  "
                f"<font color='#8EB69B'><b>Confidence</b></font>  {_safe(confidence).upper()}",
                styles["cover_sub"],
            )
        ],
    ]
    hero = Table(hero_inner, colWidths=[CONTENT_WIDTH - 36])
    hero.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
                ("LEFTPADDING", (0, 0), (-1, -1), 18),
                ("RIGHTPADDING", (0, 0), (-1, -1), 18),
                ("TOPPADDING", (0, 0), (0, 0), 22),
                ("BOTTOMPADDING", (0, -1), (0, -1), 20),
                ("TOPPADDING", (0, 1), (0, -1), 2),
                ("BOTTOMPADDING", (0, 0), (0, -2), 2),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    # Accent strip under hero
    strip = Table([[""]], colWidths=[CONTENT_WIDTH])
    strip.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), ACCENT),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(hero)
    story.append(strip)
    story.append(Spacer(1, 22))

    story.append(
        Paragraph(
            "Project Intelligence Snapshot",
            styles["h2"],
        )
    )
    story.append(AccentRule(CONTENT_WIDTH, 2.5))
    story.append(Spacer(1, 12))
    story.append(
        MetricCardRow(
            [
                ("Documents", str(snapshot.document_count)),
                ("Themes", str(theme_count)),
                ("Contradictions", str(contradiction_count)),
                ("Recommendations", str(rec_count)),
            ],
            CONTENT_WIDTH,
        )
    )
    story.append(Spacer(1, 18))

    if snapshot.synthesis and snapshot.synthesis.executive_summary:
        preview = _card_table(
            "At a glance",
            snapshot.synthesis.executive_summary[:520],
            CONTENT_WIDTH,
            styles,
            accent=ACCENT,
            badge=confidence,
        )
        story.append(preview)

    story.append(Spacer(1, 28))
    story.append(
        Paragraph(
            "This report consolidates multi-document analysis into an executive-ready "
            "briefing. Sections prioritize actionable insight over narrative prose.",
            styles["muted"],
        )
    )
    story.append(PageBreak())


def build_executive_insights_pdf(
    snapshot: ProjectIntelligenceSnapshot,
    project_name: str = "Research Project",
    generated_at: datetime | None = None,
) -> bytes:
    generated_at = generated_at or datetime.now(timezone.utc)
    styles = _styles()
    confidence = snapshot.synthesis.confidence if snapshot.synthesis else "n/a"

    story: list = []
    _cover_page(story, styles, project_name, snapshot, generated_at)

    # —— Executive Snapshot ——
    story.append(SectionHeader("Executive Snapshot", "Synthesis across the project corpus", CONTENT_WIDTH, "▣"))
    story.append(Spacer(1, 10))
    if snapshot.synthesis:
        syn = snapshot.synthesis
        story.append(_card_table("Executive Summary", syn.executive_summary, CONTENT_WIDTH, styles))
        story.append(Spacer(1, 8))
        if syn.overall_conclusion:
            story.append(
                _card_table("Overall Conclusion", syn.overall_conclusion, CONTENT_WIDTH, styles, accent=CARD)
            )
            story.append(Spacer(1, 8))
        if syn.important_numbers:
            nums = "  ·  ".join(syn.important_numbers[:8])
            story.append(_card_table("Key Metrics &amp; Figures", nums, CONTENT_WIDTH, styles, accent=SUCCESS))
            story.append(Spacer(1, 8))
        conf_note = (
            f"Overall confidence: <b>{_safe(syn.confidence).upper()}</b>"
            + (" — flagged as low confidence." if syn.low_confidence else ".")
        )
        story.append(Paragraph(conf_note, styles["muted"]))
    else:
        story.append(Paragraph("No synthesis available for this project yet.", styles["muted"]))

    story.append(Spacer(1, 16))

    # —— Key Insights ——
    story.append(SectionHeader("Key Insights", "Highest-signal findings from cross-document analysis", CONTENT_WIDTH, "★"))
    story.append(Spacer(1, 10))
    findings = snapshot.synthesis.key_findings if snapshot.synthesis else []
    if findings:
        for i, finding in enumerate(findings[:10], start=1):
            story.append(
                KeepTogether(
                    [
                        InsightCard(
                            title=f"Insight {i}",
                            body=finding,
                            width=CONTENT_WIDTH,
                            accent=ACCENT,
                            icon="◆",
                        ),
                        Spacer(1, 6),
                    ]
                )
            )
    else:
        story.append(Paragraph("No key insights recorded.", styles["muted"]))

    story.append(PageBreak())

    # —— Consensus ——
    story.append(SectionHeader("Consensus", "Areas of agreement across source documents", CONTENT_WIDTH, "✓"))
    story.append(Spacer(1, 10))
    consensus = snapshot.synthesis.consensus if snapshot.synthesis else []
    if consensus:
        for item in consensus[:10]:
            story.append(
                KeepTogether(
                    [
                        InsightCard(
                            title="Aligned finding",
                            body=item,
                            width=CONTENT_WIDTH,
                            accent=SUCCESS,
                            badge="Consensus",
                            badge_bg=SUCCESS_BG,
                            badge_fg=SUCCESS,
                            icon="✓",
                        ),
                        Spacer(1, 6),
                    ]
                )
            )
    else:
        story.append(Paragraph("No explicit consensus points identified.", styles["muted"]))

    story.append(Spacer(1, 16))

    # —— Contradictions ——
    story.append(
        SectionHeader(
            "Contradictions &amp; Disagreements",
            "Conflicting claims and unresolved tensions",
            CONTENT_WIDTH,
            "⚠",
        )
    )
    story.append(Spacer(1, 10))
    contradiction_items: list[tuple[str, str, str | None]] = []
    if snapshot.synthesis:
        for item in snapshot.synthesis.disagreements:
            contradiction_items.append(("Disagreement", item, None))
    if snapshot.gaps:
        for gap in snapshot.gaps.contradictory_findings:
            contradiction_items.append((gap.topic, gap.description, gap.confidence))

    if contradiction_items:
        for title, body, conf in contradiction_items[:12]:
            story.append(
                KeepTogether(
                    [
                        InsightCard(
                            title=title,
                            body=body,
                            width=CONTENT_WIDTH,
                            accent=WARNING,
                            badge=conf,
                            badge_bg=_confidence_bg(conf) if conf else WARNING_BG,
                            badge_fg=_confidence_color(conf) if conf else WARNING,
                            icon="!",
                        ),
                        Spacer(1, 6),
                    ]
                )
            )
    else:
        story.append(Paragraph("No material contradictions detected.", styles["muted"]))

    # Gaps (supporting context)
    if snapshot.gaps and (snapshot.gaps.missing_topics or snapshot.gaps.weakly_studied_areas):
        story.append(Spacer(1, 14))
        story.append(SectionHeader("Research Gaps", "Coverage holes and weak areas", CONTENT_WIDTH, "○"))
        story.append(Spacer(1, 8))
        for gap in (snapshot.gaps.missing_topics + snapshot.gaps.weakly_studied_areas)[:8]:
            story.append(
                _card_table(
                    f"{gap.gap_type.replace('_', ' ').title()}: {gap.topic}",
                    gap.description,
                    CONTENT_WIDTH,
                    styles,
                    accent=MUTED,
                    badge=gap.confidence,
                )
            )
            story.append(Spacer(1, 6))

    story.append(PageBreak())

    # —— Emerging Themes ——
    story.append(SectionHeader("Emerging Themes", "Topics, technologies, and concepts rising across sources", CONTENT_WIDTH, "◈"))
    story.append(Spacer(1, 10))
    chips = _theme_chips(snapshot)
    if chips:
        story.append(ChipRow(chips, CONTENT_WIDTH))
        story.append(Spacer(1, 12))
    else:
        story.append(Paragraph("No emerging themes available.", styles["muted"]))

    if snapshot.trends and snapshot.trends.common_topics:
        chart = _build_bar_chart(snapshot.trends.common_topics, CONTENT_WIDTH, 155, "Topic frequency")
        if chart:
            story.append(chart)
            story.append(Spacer(1, 10))

    # —— AI Recommendations ——
    story.append(Spacer(1, 8))
    story.append(SectionHeader("AI Recommendations", "Prioritized next actions from the intelligence engine", CONTENT_WIDTH, "→"))
    story.append(Spacer(1, 10))
    recommendations = _all_recommendations(snapshot)
    if recommendations:
        for category, rec in recommendations[:12]:
            body = rec.description
            if rec.rationale:
                body = f"{rec.description}\n\nRationale: {rec.rationale}"
            story.append(
                KeepTogether(
                    [
                        InsightCard(
                            title=f"{category}: {rec.title}",
                            body=body,
                            width=CONTENT_WIDTH,
                            accent=CARD,
                            badge=rec.confidence,
                            badge_bg=_confidence_bg(rec.confidence),
                            badge_fg=_confidence_color(rec.confidence),
                            icon="→",
                        ),
                        Spacer(1, 6),
                    ]
                )
            )
    else:
        story.append(Paragraph("No recommendations generated.", styles["muted"]))

    story.append(PageBreak())

    # —— Statistics dashboard ——
    story.append(SectionHeader("Statistics Dashboard", "Distribution of signals across the corpus", CONTENT_WIDTH, "▦"))
    story.append(Spacer(1, 10))

    tech = snapshot.top_technologies or (snapshot.trends.technologies if snapshot.trends else [])
    algo = snapshot.top_algorithms or (snapshot.trends.algorithms if snapshot.trends else [])
    concepts = snapshot.top_concepts

    kpi_rows = [
        ("Documents analyzed", str(snapshot.document_count)),
        ("Technologies tracked", str(len(tech))),
        ("Algorithms tracked", str(len(algo))),
        ("Concepts tracked", str(len(concepts))),
    ]
    if snapshot.trends:
        kpi_rows.extend(
            [
                ("Common topics", str(len(snapshot.trends.common_topics))),
                ("Emerging areas", str(len(snapshot.trends.emerging_areas))),
                ("Datasets mentioned", str(len(snapshot.trends.datasets))),
                ("Limitations noted", str(len(snapshot.trends.limitations))),
            ]
        )
    kpi_table_data = [
        [
            Paragraph(f"<b>{_safe(label)}</b>", styles["table_cell"]),
            Paragraph(_safe(value), styles["table_cell"]),
        ]
        for label, value in kpi_rows
    ]
    kpi_table = Table(kpi_table_data, colWidths=[CONTENT_WIDTH * 0.62, CONTENT_WIDTH * 0.38])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [LIGHT_CARD, WHITE]),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 14))

    if tech:
        vchart = _build_vertical_chart(tech, CONTENT_WIDTH, 145)
        if vchart:
            story.append(Paragraph("Top technologies", styles["card_title"]))
            story.append(vchart)
            story.append(Spacer(1, 10))
    if algo:
        hchart = _build_bar_chart(algo, CONTENT_WIDTH, 140, "Top algorithms")
        if hchart:
            story.append(hchart)
            story.append(Spacer(1, 10))

    # Confidence panel
    story.append(Spacer(1, 6))
    story.append(SectionHeader("Confidence Indicators", "Reliability signals for this briefing", CONTENT_WIDTH, "◎"))
    story.append(Spacer(1, 8))
    conf_rows: list[list] = [
        [
            Paragraph("<b>Signal</b>", styles["table_header"]),
            Paragraph("<b>Level</b>", styles["table_header"]),
            Paragraph("<b>Notes</b>", styles["table_header"]),
        ]
    ]
    syn_conf = snapshot.synthesis.confidence if snapshot.synthesis else "n/a"
    syn_low = snapshot.synthesis.low_confidence if snapshot.synthesis else False
    conf_rows.append(
        [
            Paragraph("Overall synthesis", styles["table_cell"]),
            Paragraph(_safe(syn_conf).upper(), styles["table_cell"]),
            Paragraph(
                "Low-confidence flag set" if syn_low else "Within expected reliability band",
                styles["table_cell"],
            ),
        ]
    )
    if snapshot.gaps:
        conf_rows.append(
            [
                Paragraph("Gap analysis", styles["table_cell"]),
                Paragraph("LOW" if snapshot.gaps.low_confidence else "OK", styles["table_cell"]),
                Paragraph(
                    f"{len(snapshot.gaps.contradictory_findings)} contradictions · "
                    f"{len(snapshot.gaps.missing_topics)} missing topics",
                    styles["table_cell"],
                ),
            ]
        )
    if snapshot.recommendations:
        conf_rows.append(
            [
                Paragraph("Recommendations", styles["table_cell"]),
                Paragraph("LOW" if snapshot.recommendations.low_confidence else "OK", styles["table_cell"]),
                Paragraph(
                    f"{len(_all_recommendations(snapshot))} actionable items",
                    styles["table_cell"],
                ),
            ]
        )
    conf_table = Table(conf_rows, colWidths=[CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.18, CONTENT_WIDTH * 0.54])
    conf_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SECONDARY),
                ("BACKGROUND", (0, 1), (-1, -1), WHITE),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(conf_table)

    story.append(PageBreak())

    # —— Document contribution ——
    story.append(
        SectionHeader(
            "Document Contribution Summary",
            "How each source contributes to themes and signals",
            CONTENT_WIDTH,
            "☰",
        )
    )
    story.append(Spacer(1, 10))
    contributions = _document_contributions(snapshot)
    if not contributions and snapshot.synthesis:
        contributions = [(title, 1) for title in snapshot.synthesis.documents_analyzed]

    if contributions:
        max_count = max(count for _, count in contributions) or 1
        rows = [
            [
                Paragraph("<b>#</b>", styles["table_header"]),
                Paragraph("<b>Document</b>", styles["table_header"]),
                Paragraph("<b>Signals</b>", styles["table_header"]),
                Paragraph("<b>Share</b>", styles["table_header"]),
            ]
        ]
        for idx, (title, count) in enumerate(contributions[:20], start=1):
            share = f"{(count / max_count) * 100:.0f}%"
            rows.append(
                [
                    Paragraph(str(idx), styles["table_cell"]),
                    Paragraph(_safe(title, 70), styles["table_cell"]),
                    Paragraph(str(count), styles["table_cell"]),
                    Paragraph(share, styles["table_cell"]),
                ]
            )
        doc_table = Table(
            rows,
            colWidths=[
                CONTENT_WIDTH * 0.08,
                CONTENT_WIDTH * 0.58,
                CONTENT_WIDTH * 0.16,
                CONTENT_WIDTH * 0.18,
            ],
        )
        doc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                    ("BACKGROUND", (0, 1), (-1, -1), WHITE),
                    ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_CARD]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(doc_table)
    else:
        story.append(Paragraph("Document contribution data is unavailable.", styles["muted"]))

    story.append(Spacer(1, 18))
    story.append(AccentRule(CONTENT_WIDTH, 2))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            f"End of Executive Intelligence Report · InsightForge AI · "
            f"{_safe(project_name)} · {generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
            styles["footer"],
        )
    )

    buffer = io.BytesIO()
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title=f"Executive Intelligence Report — {project_name}",
        author="InsightForge AI",
    )
    frame = Frame(
        LEFT_MARGIN,
        BOTTOM_MARGIN,
        CONTENT_WIDTH,
        PAGE_HEIGHT - TOP_MARGIN - BOTTOM_MARGIN,
        id="normal",
    )
    doc.addPageTemplates(
        [
            PageTemplate(
                id="executive",
                frames=[frame],
                onPage=_footer_canvas(project_name, generated_at, confidence),
            )
        ]
    )
    doc.build(story)
    return buffer.getvalue()
