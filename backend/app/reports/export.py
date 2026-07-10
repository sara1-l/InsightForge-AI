import html
import io
import json
from typing import Any

from docx import Document as DocxDocument

from app.reports.pdf_export import build_research_report_pdf
from app.schemas.research_report import ReportContentRead


def _effective_content(content: ReportContentRead, edited: ReportContentRead | None) -> ReportContentRead:
    if edited is None:
        return content
    merged_sections = {section.section_id: section for section in content.sections}
    if edited.sections:
        for section in edited.sections:
            merged_sections[section.section_id] = section
    return ReportContentRead(
        title=edited.title or content.title,
        abstract=edited.abstract if edited.abstract is not None else content.abstract,
        sections=list(merged_sections.values()),
        references=content.references,
        metadata=content.metadata,
    )


def export_markdown(content: ReportContentRead, edited: ReportContentRead | None = None) -> str:
    report = _effective_content(content, edited)
    lines = [f"# {report.title}", ""]
    if report.abstract:
        lines.extend(["## Abstract", report.abstract, ""])
    for section in report.sections:
        lines.extend([f"## {section.title}", section.content, ""])
    if report.references:
        lines.append("## References")
        for ref in report.references:
            lines.append(ref.formatted)
    return "\n".join(lines)


def export_html(content: ReportContentRead, edited: ReportContentRead | None = None) -> str:
    report = _effective_content(content, edited)
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        f"<title>{html.escape(report.title)}</title>",
        "<style>body{font-family:Georgia,serif;max-width:800px;margin:2rem auto;line-height:1.6}",
        "h1,h2{border-bottom:1px solid #ddd} .refs{font-size:0.9rem}</style></head><body>",
        f"<h1>{html.escape(report.title)}</h1>",
    ]
    if report.abstract:
        parts.append(f"<h2>Abstract</h2><p>{html.escape(report.abstract)}</p>")
    for section in report.sections:
        parts.append(f"<h2>{html.escape(section.title)}</h2>")
        parts.append(f"<div>{html.escape(section.content).replace(chr(10), '<br>')}</div>")
    if report.references:
        parts.append("<h2>References</h2><div class='refs'>")
        for ref in report.references:
            parts.append(f"<p>{html.escape(ref.formatted)}</p>")
        parts.append("</div>")
    parts.append("</body></html>")
    return "\n".join(parts)


def export_json(content: ReportContentRead, edited: ReportContentRead | None = None) -> str:
    report = _effective_content(content, edited)
    return json.dumps(report.model_dump(), indent=2)


def export_docx(content: ReportContentRead, edited: ReportContentRead | None = None) -> bytes:
    report = _effective_content(content, edited)
    doc = DocxDocument()
    doc.add_heading(report.title, level=0)
    if report.abstract:
        doc.add_heading("Abstract", level=1)
        doc.add_paragraph(report.abstract)
    for section in report.sections:
        doc.add_heading(section.title, level=1)
        for paragraph in section.content.split("\n"):
            if paragraph.strip():
                doc.add_paragraph(paragraph)
    if report.references:
        doc.add_heading("References", level=1)
        for ref in report.references:
            doc.add_paragraph(ref.formatted)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def export_pdf(
    content: ReportContentRead,
    edited: ReportContentRead | None = None,
    context: dict[str, Any] | None = None,
) -> bytes:
    """Export a professionally styled multi-page research report PDF."""
    report = _effective_content(content, edited)
    return build_research_report_pdf(report, context=context)


EXPORTERS: dict[str, Any] = {
    "markdown": (export_markdown, "text/markdown", ".md"),
    "md": (export_markdown, "text/markdown", ".md"),
    "html": (export_html, "text/html", ".html"),
    "json": (export_json, "application/json", ".json"),
    "docx": (export_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"),
    "pdf": (export_pdf, "application/pdf", ".pdf"),
}


def export_report(
    fmt: str,
    content: ReportContentRead,
    edited: ReportContentRead | None = None,
    base_filename: str = "report",
    context: dict[str, Any] | None = None,
) -> tuple[bytes | str, str, str]:
    key = fmt.lower()
    if key not in EXPORTERS:
        raise ValueError(f"Unsupported export format: {fmt}")
    exporter, mime, ext = EXPORTERS[key]
    if key == "pdf":
        result = exporter(content, edited, context=context)
    else:
        result = exporter(content, edited)
    if isinstance(result, str):
        result = result.encode("utf-8")
        if key in ("markdown", "md"):
            mime = "text/markdown; charset=utf-8"
        elif key == "html":
            mime = "text/html; charset=utf-8"
    filename = f"{base_filename}{ext}"
    return result, mime, filename
