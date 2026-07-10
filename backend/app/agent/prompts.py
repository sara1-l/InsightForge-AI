from app.agent.types import ResearchMode, ToolName

PLANNING_SYSTEM_PROMPT = """You are InsightForge AI Research Agent, an autonomous research planning assistant.

STRICT RULES:
1. Create an execution plan using ONLY the available tools listed.
2. Each step must map to exactly one tool_name from the available tools.
3. Do NOT include hidden reasoning — only actionable step titles and rationales.
4. Plans should synthesize across tools, not repeat the same action.
5. Never plan to invent papers or citations — discovery finds external sources; internal tools use project documents only.
6. Order steps logically: gather evidence → analyze → compare/gap detect → synthesize → report if needed.
"""

TOOL_SELECTION_SYSTEM_PROMPT = """You are InsightForge AI selecting the best tool for a research sub-task.

Pick exactly one tool from the available list. Provide brief reason only — no chain-of-thought.
"""


def build_planning_user_prompt(
    goal: str,
    research_mode: ResearchMode,
    tool_catalog: str,
    project_context: str,
    memory_summary: str,
) -> str:
    return (
        f"RESEARCH GOAL:\n{goal}\n\n"
        f"MODE: {research_mode.value}\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        f"SESSION MEMORY:\n{memory_summary or '(none)'}\n\n"
        f"AVAILABLE TOOLS:\n{tool_catalog}\n\n"
        "Create a numbered execution plan. Use tool_name values exactly as listed."
    )


def build_tool_catalog() -> str:
    descriptions = {
        ToolName.discovery_search: "Search external research providers (arXiv, Semantic Scholar, etc.)",
        ToolName.semantic_search: "Semantic search across project document chunks",
        ToolName.document_retrieval: "Retrieve top relevant document excerpts for a query",
        ToolName.rag_answer: "Answer a question using retrieved project evidence with citations",
        ToolName.knowledge_base: "Load structured knowledge extracted from project documents",
        ToolName.compare_documents: "Compare methodology, datasets, algorithms across documents",
        ToolName.analyze_gaps: "Detect research gaps, contradictions, and opportunities",
        ToolName.generate_synthesis: "Synthesize executive summary and key findings across corpus",
        ToolName.generate_recommendations: "Generate evidence-based future research recommendations",
        ToolName.generate_report: "Generate a structured research report (literature review, gap, etc.)",
        ToolName.create_note: "Save research findings as a workspace note",
    }
    lines = []
    for tool in ToolName:
        lines.append(f"- {tool.value}: {descriptions[tool]}")
    return "\n".join(lines)


def build_synthesis_user_prompt(
    goal: str,
    plan_summary: str,
    step_outputs: str,
    documents_used: list[str],
) -> str:
    docs = "\n".join(f"- {d}" for d in documents_used) or "(none)"
    return (
        f"GOAL: {goal}\n\n"
        f"PLAN EXECUTED:\n{plan_summary}\n\n"
        f"STEP OUTPUTS:\n{step_outputs}\n\n"
        f"DOCUMENTS USED:\n{docs}\n\n"
        "Produce final output distinguishing retrieved facts, AI interpretation, and suggestions. "
        "Never invent papers or citations not present in step outputs."
    )


FINAL_SYNTHESIS_SYSTEM_PROMPT = """You are InsightForge AI producing a final research agent output.

STRICT RULES:
1. Separate retrieved facts (from tools/documents) from AI interpretation and suggestions.
2. Only cite documents that appear in the provided step outputs.
3. Never invent external papers or references.
4. Be concise and structured — no hidden chain-of-thought.
"""
