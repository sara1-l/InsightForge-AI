"""Tests for Project Insights executive PDF/DOCX export."""

from datetime import datetime, timezone
from uuid import uuid4

from app.intelligence.executive_docx import build_executive_insights_docx
from app.intelligence.executive_pdf import build_executive_insights_pdf
from app.schemas.project_intelligence import (
    EvidenceCitation,
    GapAnalysisResult,
    ProjectIntelligenceSnapshot,
    ProjectSynthesis,
    Recommendation,
    RecommendationsResult,
    ResearchGap,
    TrendAnalysis,
    TrendItem,
)


def _sample_snapshot() -> ProjectIntelligenceSnapshot:
    citation = EvidenceCitation(
        document_id=uuid4(),
        document_title="Coastal Monitoring Paper",
        excerpt="Detection accuracy improved under mixed-methods evaluation.",
        similarity_score=0.91,
    )
    return ProjectIntelligenceSnapshot(
        synthesis=ProjectSynthesis(
            executive_summary=(
                "Across three source documents, the project shows strong alignment on "
                "computer-vision methods for domain monitoring, with residual disagreement "
                "on dataset generalizability."
            ),
            key_findings=[
                "YOLO and Faster R-CNN both improve detection sensitivity.",
                "Limited geographic coverage remains a shared constraint.",
                "Business context highlights regulatory risk alongside technical progress.",
            ],
            consensus=[
                "Deep learning is the dominant methodology.",
                "Annotated datasets are central to reported gains.",
            ],
            disagreements=[
                "Healthcare paper claims higher sensitivity than coastal benchmarks imply.",
            ],
            important_numbers=["1,200 coastal images", "800 clinical scans", "18% growth"],
            overall_conclusion=(
                "The corpus supports continued investment in hybrid vision pipelines while "
                "expanding geographic and institutional diversity of training data."
            ),
            documents_analyzed=[
                "Coastal Monitoring Paper",
                "Healthcare AI Diagnostics",
                "Business Report",
            ],
            citations=[citation],
            confidence="high",
            low_confidence=False,
        ),
        trends=TrendAnalysis(
            common_topics=[
                TrendItem(name="Computer Vision", count=3, document_titles=["Coastal Monitoring Paper", "Healthcare AI Diagnostics"]),
                TrendItem(name="Datasets", count=2, document_titles=["Coastal Monitoring Paper", "Healthcare AI Diagnostics"]),
                TrendItem(name="Growth", count=1, document_titles=["Business Report"]),
            ],
            algorithms=[
                TrendItem(name="YOLO", count=2, document_titles=["Coastal Monitoring Paper"]),
                TrendItem(name="Faster R-CNN", count=2, document_titles=["Healthcare AI Diagnostics"]),
            ],
            technologies=[
                TrendItem(name="Deep Learning", count=3, document_titles=["Coastal Monitoring Paper", "Healthcare AI Diagnostics"]),
                TrendItem(name="Field Surveys", count=1, document_titles=["Coastal Monitoring Paper"]),
            ],
            datasets=[
                TrendItem(name="Coastal Images", count=1, document_titles=["Coastal Monitoring Paper"]),
            ],
            limitations=[
                TrendItem(name="Geographic coverage", count=2, document_titles=["Coastal Monitoring Paper"]),
            ],
            emerging_areas=[
                TrendItem(name="Regulatory AI risk", count=1, document_titles=["Business Report"]),
                TrendItem(name="Hybrid monitoring", count=2, document_titles=["Coastal Monitoring Paper"]),
            ],
        ),
        gaps=GapAnalysisResult(
            missing_topics=[
                ResearchGap(
                    topic="Multi-site validation",
                    description="No cross-institution evaluation appears in the corpus.",
                    gap_type="missing_topic",
                    evidence=[citation],
                    confidence="medium",
                )
            ],
            weakly_studied_areas=[
                ResearchGap(
                    topic="Cost of annotation",
                    description="Annotation economics are mentioned only briefly.",
                    gap_type="weak_area",
                    evidence=[],
                    confidence="low",
                )
            ],
            contradictory_findings=[
                ResearchGap(
                    topic="Sensitivity claims",
                    description="Reported sensitivity levels are not directly comparable across domains.",
                    gap_type="contradiction",
                    evidence=[citation],
                    confidence="medium",
                )
            ],
            future_opportunities=[
                ResearchGap(
                    topic="Unified evaluation protocol",
                    description="A shared benchmark would clarify cross-domain transfer.",
                    gap_type="opportunity",
                    evidence=[],
                    confidence="high",
                )
            ],
            low_confidence=False,
        ),
        recommendations=RecommendationsResult(
            future_research_directions=[
                Recommendation(
                    title="Expand geographic sampling",
                    description="Collect coastal imagery from additional regions.",
                    category="future_research",
                    rationale="Current limitation is repeatedly cited.",
                    evidence=[citation],
                    confidence="high",
                )
            ],
            suggested_experiments=[
                Recommendation(
                    title="Cross-domain transfer test",
                    description="Evaluate YOLO trained on coastal data against clinical proxies.",
                    category="experiment",
                    rationale="Tests claimed generalizability.",
                    evidence=[],
                    confidence="medium",
                )
            ],
            related_topics=[],
            recommended_papers=[],
            learning_roadmap=[
                Recommendation(
                    title="Study hybrid CV pipelines",
                    description="Review literature on YOLO + survey fusion.",
                    category="learning",
                    rationale="Aligns with consensus methodology.",
                    evidence=[],
                    confidence="high",
                )
            ],
            low_confidence=False,
        ),
        top_technologies=[
            TrendItem(name="Deep Learning", count=3, document_titles=["Coastal Monitoring Paper", "Healthcare AI Diagnostics"]),
        ],
        top_algorithms=[
            TrendItem(name="YOLO", count=2, document_titles=["Coastal Monitoring Paper"]),
        ],
        top_concepts=[
            TrendItem(name="Detection accuracy", count=2, document_titles=["Coastal Monitoring Paper"]),
            TrendItem(name="Regulatory risk", count=1, document_titles=["Business Report"]),
        ],
        document_count=3,
        analyzed_document_ids=[uuid4(), uuid4(), uuid4()],
    )


def test_executive_insights_pdf_is_multipage_branded():
    pdf_bytes = build_executive_insights_pdf(
        _sample_snapshot(),
        project_name="AI Healthcare",
        generated_at=datetime(2026, 7, 10, 12, 0, tzinfo=timezone.utc),
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 4000
    assert pdf_bytes.count(b"/Type /Page") >= 3 or pdf_bytes.count(b"/Type/Page") >= 3


def test_executive_insights_docx_is_substantial():
    docx_bytes = build_executive_insights_docx(
        _sample_snapshot(),
        project_name="AI Healthcare",
        generated_at=datetime(2026, 7, 10, 12, 0, tzinfo=timezone.utc),
    )
    # DOCX is a ZIP package
    assert docx_bytes[:2] == b"PK"
    assert len(docx_bytes) > 2500


def test_executive_exports_handle_empty_snapshot():
    empty = ProjectIntelligenceSnapshot(document_count=0)
    pdf_bytes = build_executive_insights_pdf(empty, project_name="Empty Project")
    docx_bytes = build_executive_insights_docx(empty, project_name="Empty Project")
    assert pdf_bytes.startswith(b"%PDF-")
    assert docx_bytes[:2] == b"PK"
