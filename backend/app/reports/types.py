import enum


class ReportType(str, enum.Enum):
    literature_review = "literature_review"
    project_report = "project_report"
    research_gap = "research_gap"
    comparison = "comparison"
    study_material = "study_material"
    presentation = "presentation"


class CitationStyle(str, enum.Enum):
    ieee = "ieee"
    apa = "apa"
    mla = "mla"
    chicago = "chicago"


class WritingStyle(str, enum.Enum):
    academic = "academic"
    technical = "technical"
    beginner_friendly = "beginner_friendly"
    business = "business"
    executive_summary = "executive_summary"
    bullet_format = "bullet_format"


class ReportStatus(str, enum.Enum):
    pending = "pending"
    generating = "generating"
    completed = "completed"
    failed = "failed"


LITERATURE_REVIEW_SECTIONS = [
    "introduction",
    "background",
    "related_work",
    "methodology_comparison",
    "dataset_comparison",
    "technology_comparison",
    "research_trends",
    "research_gaps",
    "challenges",
    "future_scope",
    "conclusion",
    "references",
]

PROJECT_REPORT_SECTIONS = [
    "cover_page",
    "abstract",
    "executive_summary",
    "objectives",
    "key_findings",
    "document_summary",
    "ai_insights",
    "methodology",
    "comparisons",
    "recommendations",
    "references",
    "appendix",
]

RESEARCH_GAP_SECTIONS = [
    "missing_topics",
    "contradictory_findings",
    "weakly_explored_areas",
    "future_opportunities",
    "references",
]

COMPARISON_SECTIONS = [
    "comparison_overview",
    "methodology_table",
    "dataset_table",
    "algorithms_table",
    "technologies_table",
    "results_table",
    "accuracy_table",
    "advantages_limitations",
    "future_work",
    "references",
]

STUDY_MATERIAL_SECTIONS = [
    "study_notes",
    "revision_notes",
    "cheat_sheet",
    "flashcards",
    "mcqs",
    "interview_questions",
    "short_answer_questions",
]

PRESENTATION_SECTIONS = [
    "title_slide",
    "agenda",
    "problem_statement",
    "methodology",
    "results",
    "comparison",
    "future_work",
    "conclusion",
    "speaker_notes",
]


def sections_for_report_type(report_type: ReportType) -> list[str]:
    mapping = {
        ReportType.literature_review: LITERATURE_REVIEW_SECTIONS,
        ReportType.project_report: PROJECT_REPORT_SECTIONS,
        ReportType.research_gap: RESEARCH_GAP_SECTIONS,
        ReportType.comparison: COMPARISON_SECTIONS,
        ReportType.study_material: STUDY_MATERIAL_SECTIONS,
        ReportType.presentation: PRESENTATION_SECTIONS,
    }
    return mapping[report_type]
