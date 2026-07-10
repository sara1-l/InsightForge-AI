from app.reports.types import ReportType, WritingStyle

BASE_SYSTEM_PROMPT = """You are InsightForge AI, an academic research writing assistant.

STRICT RULES:
1. Synthesize across documents — never concatenate summaries.
2. Use ONLY the structured knowledge and retrieved evidence provided.
3. Every important claim must cite supporting document titles inline using [Doc: Title] markers.
4. If documents disagree, state the disagreement explicitly with both sides cited.
5. Never invent references, papers, datasets, metrics, or authors not present in the source material.
6. If evidence is insufficient for a section, say so clearly instead of guessing.
7. Merge similar ideas and avoid repeating the same point in multiple sections.
"""

WRITING_STYLE_GUIDANCE = {
    WritingStyle.academic: "Use formal academic prose suitable for a literature review or thesis chapter.",
    WritingStyle.technical: "Use precise technical language aimed at engineers and researchers.",
    WritingStyle.beginner_friendly: "Explain concepts clearly for a beginner audience without oversimplifying evidence.",
    WritingStyle.business: "Use concise business language focused on implications and decisions.",
    WritingStyle.executive_summary: "Be brief, outcome-focused, and highlight decisions and risks.",
    WritingStyle.bullet_format: "Prefer bullet lists and short paragraphs while preserving citations.",
}


def build_report_system_prompt(report_type: ReportType, writing_style: WritingStyle) -> str:
    from app.reports.types import sections_for_report_type

    section_list = sections_for_report_type(report_type)
    section_ids = ", ".join(section_list)
    style_guidance = WRITING_STYLE_GUIDANCE[writing_style]
    return (
        f"{BASE_SYSTEM_PROMPT}\n"
        f"Report type: {report_type.value}\n"
        f"Writing style: {writing_style.value}. {style_guidance}\n"
        f"Required sections (section_id must match exactly): {section_ids}\n"
        "Return one section object per required section_id."
    )


def build_report_user_prompt(
    project_name: str,
    knowledge_context: str,
    evidence_context: str,
    document_titles: list[str],
    custom_instructions: str | None = None,
) -> str:
    docs = "\n".join(f"- {title}" for title in document_titles) or "(none)"
    extra = f"\nADDITIONAL INSTRUCTIONS:\n{custom_instructions}\n" if custom_instructions else ""
    return (
        f"PROJECT: {project_name}\n"
        f"DOCUMENTS IN SCOPE:\n{docs}\n\n"
        f"STRUCTURED DOCUMENT KNOWLEDGE:\n{knowledge_context}\n\n"
        f"RETRIEVED EVIDENCE EXCERPTS:\n{evidence_context}\n"
        f"{extra}\n"
        "Generate a multi-section synthesized report. Cite document titles inline."
    )
