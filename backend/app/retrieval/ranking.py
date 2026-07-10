import re
from collections import defaultdict


def extract_query_terms(query: str) -> list[str]:
    terms = re.findall(r"[a-zA-Z0-9]{3,}", query.lower())
    seen: set[str] = set()
    unique: list[str] = []
    for term in terms:
        if term not in seen:
            seen.add(term)
            unique.append(term)
    return unique[:12]


def find_match_highlights(query: str, chunk_text: str) -> list[str]:
    terms = extract_query_terms(query)
    if not terms:
        return []
    lower_text = chunk_text.lower()
    highlights: list[str] = []
    for term in terms:
        if term in lower_text:
            highlights.append(term)
    return highlights


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def enrich_result(result: dict, query: str, rank: int) -> dict:
    enriched = dict(result)
    enriched["rank"] = rank
    enriched["similarity_percent"] = round(result["similarity_score"] * 100, 1)
    enriched["match_highlights"] = find_match_highlights(query, result["chunk_text"])
    enriched["char_count"] = len(result["chunk_text"])
    enriched["token_estimate"] = estimate_tokens(result["chunk_text"])
    return enriched


def group_results_by_document(results: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    order: list[str] = []

    for item in results:
        doc_id = str(item["document_id"])
        if doc_id not in groups:
            order.append(doc_id)
            groups[doc_id] = {
                "document_id": item["document_id"],
                "document_title": item["document_title"],
                "best_similarity_score": item["similarity_score"],
                "best_similarity_percent": item.get(
                    "similarity_percent", round(item["similarity_score"] * 100, 1)
                ),
                "chunk_count": 0,
                "chunks": [],
            }
        group = groups[doc_id]
        group["chunk_count"] += 1
        group["chunks"].append(item)
        if item["similarity_score"] > group["best_similarity_score"]:
            group["best_similarity_score"] = item["similarity_score"]
            group["best_similarity_percent"] = item.get(
                "similarity_percent", round(item["similarity_score"] * 100, 1)
            )

    return [groups[doc_id] for doc_id in order]


def sort_and_rank(results: list[dict]) -> list[dict]:
    sorted_results = sorted(results, key=lambda item: item["similarity_score"], reverse=True)
    return [enrich_result(item, "", index + 1) for index, item in enumerate(sorted_results)]
