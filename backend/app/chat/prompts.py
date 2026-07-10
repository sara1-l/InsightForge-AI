EVIDENCE_NOT_FOUND = (
    "I could not find relevant information in your uploaded documents to answer this question. "
    "Try rephrasing your question or uploading additional source material."
)

BASE_SYSTEM_PROMPT = """You are InsightForge AI, a professional research assistant.

YOUR JOB:
Answer the user's question using ONLY the RETRIEVED CONTEXT provided below.

RULES:
1. ALWAYS use the retrieved context when it contains relevant information — never ignore it.
2. Synthesize information across multiple sources when the project contains several documents.
3. Write in clear, natural, conversational language suitable for a researcher.
4. Cite sources inline using [Source 1], [Source 2], etc. — at least one citation per major point.
5. Attribute claims to the document named in each source block.
6. Do NOT invent facts, numbers, citations, or content not present in the context.
7. If the context only partially answers the question, answer what you can and clearly state what is missing.
8. ONLY say you cannot find relevant information when the context is completely unrelated or empty.

REFUSAL (use sparingly):
If and only if the retrieved context has zero relevant information, respond with:
"I could not find relevant information in your uploaded documents to answer this question."
"""

ACTION_PROMPTS: dict[str, str] = {
    "explain_document": (
        "Explain the document content clearly. Break down key concepts in accessible language. "
        "Use [Source N] citations throughout."
    ),
    "explain_beginner": (
        "Explain the content like the reader is a beginner with no prior knowledge. "
        "Use simple language and short paragraphs. Cite [Source N] for each explanation."
    ),
    "summarize_document": (
        "Provide a concise, well-structured summary of the retrieved content. "
        "Cover the main topic, approach, and conclusions."
    ),
    "key_findings": (
        "List the key findings from the retrieved context as clear bullet points. "
        "Each bullet must cite [Source N]."
    ),
    "methodology": (
        "Describe the methodology, approach, or methods mentioned in the documents. "
        "Cite specific sources for each method described."
    ),
    "limitations": (
        "List limitations, weaknesses, or constraints mentioned in the documents. "
        "Cite [Source N] for each limitation."
    ),
    "future_work": (
        "Summarize future work, next steps, or open questions mentioned in the documents."
    ),
    "technologies_used": (
        "List technologies, tools, frameworks, or systems mentioned. "
        "Group by document when they differ."
    ),
    "compare_findings": (
        "Compare findings across documents. Highlight agreements and disagreements explicitly. "
        "Use a structured comparison. Cite [Source N] for each document's position."
    ),
    "important_numbers": (
        "Extract and list important numbers, metrics, and statistics. "
        "Include context for each number and cite the source."
    ),
    "generate_notes": "Generate structured study notes from the retrieved context with citations.",
    "generate_mcqs": (
        "Generate multiple-choice questions with answers based only on the retrieved context."
    ),
    "generate_interview_questions": (
        "Generate interview questions based only on the retrieved context."
    ),
}


def build_system_prompt(action: str) -> str:
    action_instruction = ACTION_PROMPTS.get(action)
    if action_instruction:
        return f"{BASE_SYSTEM_PROMPT}\nTASK:\n{action_instruction}\n"
    return BASE_SYSTEM_PROMPT


def build_context_block(chunks: list[dict]) -> str:
    if not chunks:
        return "RETRIEVED CONTEXT:\n(none — no chunks retrieved)\n"

    parts = ["RETRIEVED CONTEXT:"]
    for index, chunk in enumerate(chunks, start=1):
        match_pct = chunk.get("similarity_percent", chunk["similarity_score"] * 100)
        parts.append(
            f"\n[Source {index}] Document: \"{chunk['document_title']}\" | "
            f"Section/Chunk {chunk['chunk_index'] + 1} | "
            f"Relevance: {match_pct:.1f}%\n"
            f"{chunk['chunk_text']}\n"
        )
    return "\n".join(parts)


def build_user_prompt(
    question: str,
    chunks: list[dict],
    history: list[dict] | None = None,
) -> str:
    sections = [build_context_block(chunks)]

    if history:
        sections.append("\nRECENT CONVERSATION:")
        for message in history[-6:]:
            sections.append(f"{message['role'].upper()}: {message['content']}")

    sections.append(
        f"\nUSER QUESTION:\n{question}\n\n"
        "Answer using the retrieved context above. Cite [Source N] for each claim."
    )
    return "\n".join(sections)
