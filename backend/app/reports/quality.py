from uuid import UUID

from app.reports.llm_schemas import GeneratedReportLLM, ReportSectionLLM
from app.reports.types import sections_for_report_type, ReportType


def normalize_sections(
    llm_result: GeneratedReportLLM,
    report_type: ReportType,
) -> list[ReportSectionLLM]:
    required = sections_for_report_type(report_type)
    by_id = {section.section_id: section for section in llm_result.sections}
    normalized: list[ReportSectionLLM] = []
    for section_id in required:
        section = by_id.get(section_id)
        if section is None:
            normalized.append(
                ReportSectionLLM(
                    section_id=section_id,
                    title=section_id.replace("_", " ").title(),
                    content="Insufficient evidence in the selected documents to synthesize this section.",
                    cited_documents=[],
                )
            )
        else:
            normalized.append(section)
    return normalized


def validate_cited_documents(
    sections: list[ReportSectionLLM],
    valid_titles: set[str],
) -> tuple[list[ReportSectionLLM], list[str]]:
    warnings: list[str] = []
    cleaned: list[ReportSectionLLM] = []
    valid_lower = {title.lower() for title in valid_titles}

    for section in sections:
        valid_cites = [
            title
            for title in section.cited_documents
            if title.lower() in valid_lower
        ]
        invalid = [
            title
            for title in section.cited_documents
            if title.lower() not in valid_lower
        ]
        if invalid:
            warnings.append(
                f"Removed invalid citations in {section.section_id}: {', '.join(invalid)}"
            )
        cleaned.append(
            ReportSectionLLM(
                section_id=section.section_id,
                title=section.title,
                content=section.content,
                cited_documents=valid_cites,
                disagreement_note=section.disagreement_note,
            )
        )
    return cleaned, warnings


def dedupe_section_content(sections: list[ReportSectionLLM]) -> list[ReportSectionLLM]:
    seen_sentences: set[str] = set()
    result: list[ReportSectionLLM] = []
    for section in sections:
        sentences = [s.strip() for s in section.content.replace("\n", " ").split(".") if s.strip()]
        unique: list[str] = []
        for sentence in sentences:
            key = sentence.lower()[:120]
            if key in seen_sentences:
                continue
            seen_sentences.add(key)
            unique.append(sentence)
        content = ". ".join(unique)
        if content and not content.endswith("."):
            content += "."
        result.append(
            ReportSectionLLM(
                section_id=section.section_id,
                title=section.title,
                content=content or section.content,
                cited_documents=section.cited_documents,
                disagreement_note=section.disagreement_note,
            )
        )
    return result


def collect_cited_document_ids(
    sections: list[ReportSectionLLM],
    title_to_id: dict[str, UUID],
) -> list[UUID]:
    cited: list[UUID] = []
    seen: set[UUID] = set()
    for section in sections:
        for title in section.cited_documents:
            doc_id = title_to_id.get(title.lower())
            if doc_id and doc_id not in seen:
                seen.add(doc_id)
                cited.append(doc_id)
    return cited


def build_quality_report(
    warnings: list[str],
    confidence: str,
    chunk_count: int,
    document_count: int,
) -> dict:
    return {
        "warnings": warnings,
        "confidence": confidence,
        "chunk_count": chunk_count,
        "document_count": document_count,
        "citation_validation_passed": not any("invalid citations" in w.lower() for w in warnings),
    }
