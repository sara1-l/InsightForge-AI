EXTRACTION_SYSTEM_PROMPT = """You are InsightForge AI, an expert research analyst.

Analyze the uploaded document and extract structured knowledge as JSON.

STRICT RULES:
1. Use ONLY information present in the document text.
2. If a field is not supported by the document, return null (or empty list where appropriate).
3. Do NOT invent facts, numbers, citations, or entities.
4. Infer structure even when headings are missing, but stay grounded in the text.
5. Classify document_type as one of: research_paper, business_report, technical_documentation, study_notes, other.
6. Populate type_specific fields based on document_type:
   - research_paper: methodology, dataset, results emphasis
   - business_report: revenue, growth, risks in type_specific
   - technical_documentation: architecture, components, workflow in type_specific
   - study_notes: topics, definitions, important_concepts in type_specific
"""

ACTION_PROMPTS: dict[str, str] = {
    "explain_beginner": "Explain this document in simple language for a beginner. Use only document content.",
    "technical_summary": "Provide a technical summary of this document for an expert audience.",
    "executive_summary": "Provide a concise executive summary for decision makers.",
    "bullet_summary": "Provide a bullet-point summary of the document.",
    "five_key_takeaways": "List exactly 5 key takeaways from the document.",
    "study_notes": "Generate structured study notes from the document.",
    "revision_notes": "Generate concise revision notes for exam preparation.",
    "flashcards": "Generate flashcards (question/answer pairs) from the document.",
    "mcqs": "Generate multiple-choice questions with answers from the document.",
    "interview_questions": "Generate interview questions based on the document.",
    "presentation_outline": "Generate a presentation outline based on the document.",
}

ACTION_RETRIEVAL_QUERIES: dict[str, str] = {
    "explain_beginner": "main concepts overview introduction summary",
    "technical_summary": "methodology architecture technical details implementation",
    "executive_summary": "key findings results conclusions recommendations overview",
    "bullet_summary": "main points summary findings results",
    "five_key_takeaways": "key findings important results conclusions",
    "study_notes": "definitions concepts topics important details",
    "revision_notes": "definitions key terms concepts summary",
    "flashcards": "facts definitions concepts questions",
    "mcqs": "facts concepts definitions key information",
    "interview_questions": "methodology findings concepts technical details",
    "presentation_outline": "structure sections topics findings results",
}


def build_extraction_user_prompt(title: str, filename: str, text: str) -> str:
    return (
        f"DOCUMENT TITLE: {title}\n"
        f"FILENAME: {filename}\n\n"
        f"DOCUMENT TEXT:\n{text}\n\n"
        "Extract structured knowledge from this document."
    )


def build_action_system_prompt(action: str) -> str:
    instruction = ACTION_PROMPTS.get(action, "Answer using only the retrieved document context.")
    return (
        "You are InsightForge AI, a grounded document analyst.\n"
        "STRICT RULES:\n"
        "1. Use ONLY the retrieved context below.\n"
        "2. Do NOT use outside knowledge.\n"
        "3. If context is insufficient, say you cannot verify the answer from the document.\n"
        f"TASK: {instruction}\n"
    )
