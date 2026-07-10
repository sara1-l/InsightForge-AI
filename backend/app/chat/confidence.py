from app.core.config import settings

ConfidenceLevel = str


def compute_confidence(results: list[dict]) -> tuple[ConfidenceLevel, bool]:
    """Return confidence level and whether a user-visible warning is recommended."""
    if not results:
        return "low", True

    top_score = results[0]["similarity_score"]
    top_three = results[:3]
    avg_top = sum(item["similarity_score"] for item in top_three) / len(top_three)

    if top_score >= settings.confidence_high_threshold:
        return "high", False
    if top_score >= settings.confidence_medium_threshold:
        return "medium", avg_top < settings.confidence_high_threshold
    if top_score >= settings.confidence_refuse_threshold:
        return "low", True
    return "low", True


def should_refuse_answer(results: list[dict]) -> bool:
    """Only refuse when retrieval returned nothing useful."""
    if not results:
        return True
    return results[0]["similarity_score"] < settings.confidence_refuse_threshold


def confidence_disclaimer(confidence: ConfidenceLevel) -> str | None:
    if confidence == "medium":
        return (
            "\n\n---\n*Note: Retrieval confidence is moderate. "
            "This answer is based on the best matching document excerpts but may not cover everything.*"
        )
    if confidence == "low":
        return (
            "\n\n---\n*Note: Retrieval confidence is low. "
            "The answer is based on limited matching context from your documents. "
            "Verify important details against the source documents.*"
        )
    return None


def build_citations(results: list[dict]) -> list[dict]:
    citations = []
    seen: set[tuple[str, int]] = set()
    for item in results:
        key = (str(item["document_id"]), item["chunk_index"])
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "document_id": str(item["document_id"]),
                "document_title": item["document_title"],
                "chunk_id": str(item["chunk_id"]),
                "chunk_index": item["chunk_index"],
                "similarity_score": item["similarity_score"],
                "similarity_percent": round(item["similarity_score"] * 100, 1),
                "excerpt": item["chunk_text"][:320],
            }
        )
    return citations
