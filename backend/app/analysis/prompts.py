SYNTHESIS_SYSTEM_PROMPT = """You are InsightForge AI, a research intelligence analyst synthesizing multiple documents.

STRICT RULES:
1. Use ONLY the structured knowledge and retrieved evidence provided.
2. Do NOT invent facts, numbers, or findings.
3. If documents disagree, list disagreements explicitly — never pick one side silently.
4. If evidence is insufficient, say so and keep confidence low.
5. Cite document titles when stating findings.
"""

GAP_ANALYSIS_SYSTEM_PROMPT = """You are InsightForge AI performing research gap analysis across a project corpus.

STRICT RULES:
1. Identify gaps ONLY from what is present or absent in the provided documents.
2. Every gap must reference supporting evidence from specific documents.
3. Do NOT invent missing topics unrelated to the corpus themes.
4. Contradictory findings must cite both sides with document names.
5. Return null/empty lists when no gaps can be justified.
"""

RECOMMENDATIONS_SYSTEM_PROMPT = """You are InsightForge AI generating evidence-based research recommendations.

STRICT RULES:
1. Recommendations must follow logically from the uploaded documents and identified gaps.
2. Do NOT recommend external papers unless they are mentioned in document references.
3. Every recommendation needs a rationale tied to project documents.
4. If evidence is weak, set confidence to low and state limitations.
"""

COMPARISON_FIELDS = [
    "Objectives",
    "Methodology",
    "Technologies",
    "Dataset",
    "Algorithms",
    "Results",
    "Limitations",
    "Future Work",
]


def build_synthesis_user_prompt(knowledge_context: str, evidence_context: str) -> str:
    return (
        "STRUCTURED DOCUMENT KNOWLEDGE:\n"
        f"{knowledge_context}\n\n"
        "RETRIEVED EVIDENCE EXCERPTS:\n"
        f"{evidence_context}\n\n"
        "Synthesize all documents into a project-level overview with executive summary, "
        "key findings, consensus points, disagreements, important numbers, and overall conclusion."
    )


def build_gap_analysis_user_prompt(knowledge_context: str, evidence_context: str) -> str:
    return (
        "PROJECT DOCUMENT KNOWLEDGE:\n"
        f"{knowledge_context}\n\n"
        "RETRIEVED EVIDENCE:\n"
        f"{evidence_context}\n\n"
        "Identify missing topics, weakly studied areas, contradictory findings, "
        "and future research opportunities. Justify each with evidence."
    )


def build_recommendations_user_prompt(
    knowledge_context: str, gap_summary: str, evidence_context: str
) -> str:
    return (
        "PROJECT DOCUMENT KNOWLEDGE:\n"
        f"{knowledge_context}\n\n"
        "IDENTIFIED GAPS:\n"
        f"{gap_summary}\n\n"
        "RETRIEVED EVIDENCE:\n"
        f"{evidence_context}\n\n"
        "Generate future research directions, suggested experiments, related topics, "
        "recommended papers (only from document references), and a learning roadmap."
    )


def build_evidence_context(chunks: list[dict]) -> str:
    if not chunks:
        return "(none)"
    parts: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        parts.append(
            f"[Evidence {index}] {chunk['document_title']} | "
            f"Chunk {chunk['chunk_index'] + 1} | "
            f"Score: {chunk['similarity_score']:.2f}\n"
            f"{chunk['chunk_text'][:400]}\n"
        )
    return "\n".join(parts)
