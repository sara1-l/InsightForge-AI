import asyncio
from typing import Any
from uuid import UUID

from app.agent.registry import AgentContext, ToolResult
from app.agent.types import ToolName
from app.analysis.knowledge_base import project_knowledge_base
from app.analysis.prompts import build_evidence_context
from app.chat.confidence import build_citations, compute_confidence, should_refuse_answer
from app.chat.prompts import EVIDENCE_NOT_FOUND, build_system_prompt, build_user_prompt
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.reports.types import ReportType, WritingStyle
from app.schemas.discovery import DiscoverySearchRequest
from app.schemas.research_report import GenerateReportRequest
from app.schemas.workspace import NoteSourceType, WorkspaceNoteCreate
from app.services.discovery_service import discovery_service
from app.services.project_intelligence_service import project_intelligence_engine
from app.services.report_service import report_service
from app.services.retrieval_service import retrieval_service
from app.services.workspace_service import workspace_service


def _query_from_context(context: AgentContext, params: dict[str, Any]) -> str:
    return params.get("query") or context.goal


def _doc_ids(context: AgentContext) -> list[UUID] | None:
    if context.document_ids:
        return context.document_ids
    stored = context.memory.data.get("selected_document_ids") or []
    return [UUID(doc_id) for doc_id in stored] if stored else None


def discovery_search_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    topic = params.get("topic") or context.goal
    request = DiscoverySearchRequest(topic=topic[:512], max_results=20)
    try:
        response = asyncio.run(
            discovery_service.search(context.db, context.user, request)
        )
    except Exception as exc:
        return ToolResult(success=False, summary=str(exc), progress_message="Discovery search failed")

    titles = [item.title for item in response.results[:8]]
    context.memory.add_finding(f"Discovery found {len(response.results)} results for: {topic}")
    return ToolResult(
        success=True,
        summary=f"Found {len(response.results)} external results for '{topic}'",
        data={
            "search_id": str(response.search_id),
            "total_results": response.total_results,
            "top_results": [
                {"title": r.title, "source": r.source, "url": r.url}
                for r in response.results[:8]
            ],
            "overview": response.overview.model_dump() if response.overview else None,
        },
        documents_used=titles,
        progress_message="Searching external research providers...",
        artifact_type="discovery_search",
        artifact_id=str(response.search_id),
    )


def semantic_search_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    query = _query_from_context(context, params)
    doc_ids = _doc_ids(context)
    chunks = retrieval_service.semantic_search_diverse(
        context.db,
        context.user,
        query,
        project_id=context.project_id,
        document_ids=doc_ids,
        per_document_k=2,
    )
    titles = list({chunk["document_title"] for chunk in chunks})
    return ToolResult(
        success=True,
        summary=f"Retrieved {len(chunks)} evidence chunks across {len(titles)} documents",
        data={"chunks": chunks[:12], "query": query},
        documents_used=titles,
        progress_message="Searching project documents...",
    )


def document_retrieval_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    return semantic_search_tool(context, params)


def rag_answer_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    query = params.get("question") or context.goal
    doc_ids = _doc_ids(context)
    chunks = retrieval_service.semantic_search_diverse(
        context.db,
        context.user,
        query,
        project_id=context.project_id,
        document_ids=doc_ids,
        per_document_k=2,
    )
    titles = list({chunk["document_title"] for chunk in chunks})

    if should_refuse_answer(chunks):
        return ToolResult(
            success=True,
            summary=EVIDENCE_NOT_FOUND,
            data={"answer": EVIDENCE_NOT_FOUND, "citations": []},
            documents_used=titles,
            progress_message="Answering from retrieved evidence...",
        )

    confidence_str, _ = compute_confidence(chunks)
    citations = build_citations(chunks)
    system_prompt = build_system_prompt("chat")
    user_prompt = build_user_prompt(query, chunks, history=[])
    try:
        answer = llm_service.generate_response(system_prompt, user_prompt)
    except LLMProviderError as exc:
        return ToolResult(success=False, summary=exc.user_message)

    context.memory.add_finding(answer[:200])
    return ToolResult(
        success=True,
        summary=answer[:300],
        data={
            "answer": answer,
            "confidence": confidence_str,
            "citations": [c.model_dump() for c in citations],
        },
        documents_used=titles,
        progress_message="Generating evidence-based answer...",
    )


def knowledge_base_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    doc_ids = _doc_ids(context)
    items = project_knowledge_base.load_project_knowledge(
        context.db, context.user, context.project_id, doc_ids
    )
    with_knowledge = [item for item in items if item.knowledge is not None]
    context_text = project_knowledge_base.format_knowledge_context(with_knowledge)
    titles = [item.document_title for item in with_knowledge]
    return ToolResult(
        success=True,
        summary=f"Loaded structured knowledge from {len(with_knowledge)} documents",
        data={"knowledge_context": context_text[:8000], "document_count": len(with_knowledge)},
        documents_used=titles,
        progress_message="Reading document knowledge...",
    )


def compare_documents_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    doc_ids = _doc_ids(context)
    items = project_knowledge_base.load_project_knowledge(
        context.db, context.user, context.project_id, doc_ids
    )
    if len(items) < 2:
        return ToolResult(
            success=False,
            summary="At least two documents required for comparison",
            progress_message="Comparing methodologies...",
        )
    compare_ids = doc_ids or [item.document_id for item in items[:4]]
    result = project_intelligence_engine.compare_documents(
        context.db, context.user, context.project_id, compare_ids[:4]
    )
    titles = [doc.document_title for doc in result.documents]
    return ToolResult(
        success=True,
        summary=f"Compared {len(titles)} documents — {len(result.differences)} differences found",
        data=result.model_dump(),
        documents_used=titles,
        progress_message="Comparing methodologies...",
        artifact_type="comparison",
    )


def analyze_gaps_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    gaps = project_intelligence_engine.analyze_gaps(
        context.db, context.user, context.project_id
    )
    titles: list[str] = []
    for gap_list in [gaps.missing_topics, gaps.contradictory_findings, gaps.weakly_studied_areas]:
        for gap in gap_list:
            for ev in gap.evidence:
                if ev.document_title not in titles:
                    titles.append(ev.document_title)
    return ToolResult(
        success=True,
        summary=(
            f"Found {len(gaps.missing_topics)} gaps, "
            f"{len(gaps.contradictory_findings)} contradictions"
        ),
        data=gaps.model_dump(),
        documents_used=titles,
        progress_message="Detecting research gaps...",
        artifact_type="gap_analysis",
    )


def generate_synthesis_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    synthesis = project_intelligence_engine.synthesize(
        context.db, context.user, context.project_id
    )
    return ToolResult(
        success=True,
        summary=synthesis.executive_summary[:300],
        data=synthesis.model_dump(),
        documents_used=synthesis.documents_analyzed,
        progress_message="Synthesizing findings...",
        artifact_type="synthesis",
    )


def generate_recommendations_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    recs = project_intelligence_engine.generate_recommendations(
        context.db, context.user, context.project_id
    )
    titles: list[str] = []
    for rec_list in [
        recs.future_research_directions,
        recs.suggested_experiments,
        recs.learning_roadmap,
    ]:
        for rec in rec_list:
            for ev in rec.evidence:
                if ev.document_title not in titles:
                    titles.append(ev.document_title)
    return ToolResult(
        success=True,
        summary=f"Generated {len(recs.future_research_directions)} research directions",
        data=recs.model_dump(),
        documents_used=titles,
        progress_message="Generating recommendations...",
        artifact_type="recommendations",
    )


def generate_report_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    report_type_str = params.get("report_type", "literature_review")
    try:
        report_type = ReportType(report_type_str)
    except ValueError:
        report_type = ReportType.literature_review

    writing_style = WritingStyle.academic
    if context.research_mode.value == "beginner_mode":
        writing_style = WritingStyle.beginner_friendly
    elif context.research_mode.value == "quick_answer":
        writing_style = WritingStyle.executive_summary

    payload = GenerateReportRequest(
        report_type=report_type,
        document_ids=_doc_ids(context),
        title=params.get("title"),
        writing_style=writing_style,
    )
    report = report_service.generate_report(
        context.db, context.user, context.project_id, payload
    )
    docs = report.current_version.content.metadata.get("documents_analyzed", []) if report.current_version else []
    return ToolResult(
        success=True,
        summary=f"Generated {report.report_type.value} report: {report.title}",
        data={"report_id": str(report.id), "title": report.title},
        documents_used=docs if isinstance(docs, list) else [],
        progress_message="Generating report...",
        artifact_type="report",
        artifact_id=str(report.id),
    )


def create_note_tool(context: AgentContext, params: dict[str, Any]) -> ToolResult:
    content = params.get("content") or context.step_outputs[-1].get("summary", "") if context.step_outputs else ""
    if not content and context.memory.data.get("recent_findings"):
        content = "\n".join(f"- {f}" for f in context.memory.data["recent_findings"][-5:])

    note = workspace_service.create_note(
        context.db,
        context.user,
        WorkspaceNoteCreate(
            project_id=context.project_id,
            source_type=NoteSourceType.ai_response,
            title=params.get("title", f"Agent: {context.goal[:60]}"),
            content=content or "Research agent findings.",
        ),
    )
    return ToolResult(
        success=True,
        summary=f"Saved note: {note.title}",
        data={"note_id": str(note.id), "title": note.title},
        progress_message="Saving research note...",
        artifact_type="note",
        artifact_id=str(note.id),
    )


def register_all_tools(registry) -> None:
    from app.agent.registry import RegisteredTool

    registry.register(
        RegisteredTool(ToolName.discovery_search, "Search external research providers", discovery_search_tool)
    )
    registry.register(
        RegisteredTool(ToolName.semantic_search, "Semantic search project documents", semantic_search_tool)
    )
    registry.register(
        RegisteredTool(ToolName.document_retrieval, "Retrieve relevant document excerpts", document_retrieval_tool)
    )
    registry.register(
        RegisteredTool(ToolName.rag_answer, "Answer using RAG with citations", rag_answer_tool)
    )
    registry.register(
        RegisteredTool(ToolName.knowledge_base, "Load structured document knowledge", knowledge_base_tool)
    )
    registry.register(
        RegisteredTool(ToolName.compare_documents, "Compare documents across dimensions", compare_documents_tool)
    )
    registry.register(
        RegisteredTool(ToolName.analyze_gaps, "Detect research gaps and contradictions", analyze_gaps_tool)
    )
    registry.register(
        RegisteredTool(ToolName.generate_synthesis, "Synthesize project-level findings", generate_synthesis_tool)
    )
    registry.register(
        RegisteredTool(
            ToolName.generate_recommendations,
            "Generate future research recommendations",
            generate_recommendations_tool,
        )
    )
    registry.register(
        RegisteredTool(ToolName.generate_report, "Generate structured research report", generate_report_tool)
    )
    registry.register(
        RegisteredTool(ToolName.create_note, "Save findings as workspace note", create_note_tool)
    )
