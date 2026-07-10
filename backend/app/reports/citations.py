from uuid import UUID

from app.reports.types import CitationStyle


def _first_author_from_title(title: str) -> str:
    words = title.split()
    if not words:
        return "Unknown"
    if len(words) == 1:
        return words[0]
    return words[0]


def format_inline_citation(index: int, style: CitationStyle) -> str:
    if style == CitationStyle.ieee:
        return f"[{index}]"
    if style == CitationStyle.apa:
        return f"({index})"
    if style == CitationStyle.mla:
        return f"({index})"
    return f"[{index}]"


def format_reference_entry(
    index: int,
    document_title: str,
    original_filename: str,
    style: CitationStyle,
    knowledge_references: list[str] | None = None,
) -> str:
    ref_hint = (knowledge_references or [None])[0]
    author = _first_author_from_title(document_title)
    year = "n.d."
    if ref_hint and any(char.isdigit() for char in ref_hint):
        for token in ref_hint.replace(",", " ").split():
            if len(token) == 4 and token.isdigit():
                year = token
                break

    if style == CitationStyle.ieee:
        return f"[{index}] {author}, \"{document_title},\" InsightForge project document, {year}."
    if style == CitationStyle.apa:
        return f"{author}. ({year}). {document_title} [Project document]."
    if style == CitationStyle.mla:
        return f"{author}. \"{document_title}.\" Project document, {year}."
    return f"{author}. {document_title}. Project document, {year}."


def build_reference_list(
    documents: list[dict],
    style: CitationStyle,
) -> list[dict]:
    references: list[dict] = []
    for index, doc in enumerate(documents, start=1):
        references.append(
            {
                "key": str(index),
                "document_id": str(doc["document_id"]),
                "document_title": doc["document_title"],
                "formatted": format_reference_entry(
                    index,
                    doc["document_title"],
                    doc.get("original_filename", ""),
                    style,
                    doc.get("knowledge_references"),
                ),
            }
        )
    return references


def replace_doc_markers_with_keys(content: str, title_to_key: dict[str, str]) -> str:
    updated = content
    for title, key in title_to_key.items():
        updated = updated.replace(f"[Doc: {title}]", f"[{key}]")
        updated = updated.replace(f"[doc: {title}]", f"[{key}]")
    return updated


def document_title_map(items) -> dict[str, UUID]:
    mapping: dict[str, UUID] = {}
    for item in items:
        mapping[item.document_title.lower()] = item.document_id
        mapping[item.original_filename.lower()] = item.document_id
    return mapping
