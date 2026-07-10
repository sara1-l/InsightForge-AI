"""Tests for professional research report PDF export."""

from datetime import datetime, timezone

from app.reports.export import export_pdf
from app.schemas.research_report import (
    ReportContentRead,
    ReportReferenceRead,
    ReportSectionRead,
)


def _sample_report() -> ReportContentRead:
    return ReportContentRead(
        title="Comparative Analysis of Retrieval-Augmented Generation Systems",
        abstract=(
            "This report synthesizes findings across multiple research documents, "
            "highlighting methodological differences, shared conclusions, and open gaps."
        ),
        sections=[
            ReportSectionRead(
                section_id="executive_summary",
                title="Executive Summary",
                content="RAG systems improve factual grounding when retrieval quality is high.",
            ),
            ReportSectionRead(
                section_id="introduction",
                title="Introduction",
                content=(
                    "Retrieval-augmented generation combines parametric knowledge with "
                    "external evidence. This section outlines the scope of the review."
                ),
                cited_documents=["Paper A"],
            ),
            ReportSectionRead(
                section_id="key_findings",
                title="Key Findings",
                content=(
                    "- Dense retrieval outperforms sparse methods on semantic queries.\n"
                    "- Citation faithfulness remains a challenge in long-form answers.\n"
                    "- Hybrid ranking improves recall without large latency costs."
                ),
                cited_documents=["Paper A", "Paper B"],
                disagreement_note="Paper A reports higher latency than Paper B under similar settings.",
            ),
            ReportSectionRead(
                section_id="recommendations",
                title="Recommendations",
                content="Adopt hybrid retrieval and enforce citation verification before publication.",
            ),
        ],
        references=[
            ReportReferenceRead(
                key="1",
                document_id="00000000-0000-0000-0000-000000000001",
                document_title="Paper A",
                formatted="[1] Author A. Paper A. 2024.",
            ),
            ReportReferenceRead(
                key="2",
                document_id="00000000-0000-0000-0000-000000000002",
                document_title="Paper B",
                formatted="[2] Author B. Paper B. 2023.",
            ),
        ],
        metadata={
            "confidence": "high",
            "documents_analyzed": ["Paper A", "Paper B", "Survey C"],
            "synthesis_notes": "Overall agreement on hybrid retrieval benefits.",
        },
    )


def test_export_pdf_produces_valid_multipage_pdf():
    pdf_bytes = export_pdf(
        _sample_report(),
        context={
            "report_type": "literature_review",
            "citation_style": "ieee",
            "writing_style": "academic",
            "generated_at": datetime(2026, 7, 10, tzinfo=timezone.utc),
            "quality_report": {
                "confidence": "high",
                "document_count": 3,
                "chunk_count": 42,
                "warnings": [],
            },
        },
    )
    assert pdf_bytes[:5] == b"%PDF-"
    assert len(pdf_bytes) > 2500
    # Multi-page reports should contain more than one page object
    assert pdf_bytes.count(b"/Type /Page") >= 2 or pdf_bytes.count(b"/Type/Page") >= 2


def test_export_pdf_without_context_still_works():
    pdf_bytes = export_pdf(_sample_report())
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000
