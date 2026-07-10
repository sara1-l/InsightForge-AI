from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from io import StringIO
from uuid import UUID

import fitz
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.agent.types import StepStatus
from app.core.config import settings
from app.core.exceptions import bad_request, not_found
from app.models.ai_trace import AIResponseTrace
from app.models.document import Document, DocumentStatus
from app.models.document_processing_log import DocumentProcessingLog, ProcessingEventType
from app.models.research_agent import AgentSession, AgentStep
from app.models.user import User
from app.schemas.debug import (
    AgentRunDebugRead,
    DebugErrorRead,
    DebugSessionSummaryRead,
    ModelObservabilityRead,
    PerformanceProfilerRead,
    PerformanceSegmentRead,
    PipelineStageRead,
    ProjectDebugOverviewRead,
    PromptInspectorRead,
    RetrievalDebugChunkRead,
    TimelineEventRead,
    ToolExecutionRead,
    TraceDebugRead,
)
from app.schemas.traces import AIResponseTraceRead
from app.services.project_service import project_service
from app.services.trace_service import trace_service

PIPELINE_LABELS = {
    "user_question": "User Question",
    "intent_detection": "Intent Detection",
    "selected_tools": "Selected Tool(s)",
    "discovery": "Discovery",
    "semantic_search": "Semantic Search",
    "vector_retrieval": "Vector Retrieval",
    "retrieved_chunks": "Retrieved Chunks",
    "prompt_construction": "Prompt Construction",
    "llm_request": "LLM Request",
    "llm_response": "LLM Response",
    "citation_generation": "Citation Generation",
    "final_answer": "Final Answer",
    "agent_planning": "Agent Planning",
    "agent_execution": "Agent Execution",
    "agent_synthesis": "Agent Synthesis",
}


class DebugService:
    def get_trace_debug(self, db: Session, user: User, trace_id: UUID) -> TraceDebugRead:
        trace = trace_service.get_trace(db, user, trace_id)
        return self._build_trace_debug(db, trace)

    def get_message_debug(self, db: Session, user: User, message_id: UUID) -> TraceDebugRead:
        trace = trace_service.get_trace_for_chat_message(db, user, message_id)
        return self._build_trace_debug(db, trace)

    def get_agent_run_debug(self, db: Session, user: User, session_id: UUID) -> AgentRunDebugRead:
        session = db.scalar(
            select(AgentSession)
            .options(selectinload(AgentSession.steps))
            .where(AgentSession.id == session_id, AgentSession.user_id == user.id)
        )
        if session is None:
            raise not_found("Agent session")

        linked_trace = db.scalar(
            select(AIResponseTrace).where(
                AIResponseTrace.agent_session_id == session.id,
                AIResponseTrace.user_id == user.id,
            )
        )

        tool_executions: list[ToolExecutionRead] = []
        timeline: list[TimelineEventRead] = []
        pipeline: list[PipelineStageRead] = []
        errors: list[DebugErrorRead] = []
        total_ms = 0.0

        planning_stage = PipelineStageRead(
            stage="agent_planning",
            label=PIPELINE_LABELS["agent_planning"],
            status="completed" if session.plan else "skipped",
            duration_ms=None,
            metadata={"step_count": len(session.plan or [])},
        )
        pipeline.append(planning_stage)
        timeline.append(
            TimelineEventRead(
                timestamp=session.created_at,
                label="Agent run started",
                stage="agent_planning",
            )
        )

        for step in sorted(session.steps, key=lambda item: item.step_number):
            duration_ms = self._step_duration_ms(step)
            total_ms += duration_ms or 0.0
            success = step.status == StepStatus.completed
            output = step.output_data or {}
            tool_executions.append(
                ToolExecutionRead(
                    order=step.step_number,
                    tool_name=step.tool_name,
                    status=step.status.value,
                    duration_ms=duration_ms,
                    input_summary=self._summarize_payload(step.input_data),
                    output_summary=output.get("summary") or step.progress_message,
                    retry_count=0,
                    success=success,
                )
            )
            pipeline.append(
                PipelineStageRead(
                    stage=f"tool_{step.tool_name}",
                    label=step.title or step.tool_name,
                    status=step.status.value,
                    duration_ms=duration_ms,
                    metadata={"tool_name": step.tool_name},
                )
            )
            timeline.append(
                TimelineEventRead(
                    timestamp=step.updated_at,
                    label=f"{step.tool_name} {step.status.value}",
                    stage=step.tool_name,
                    metadata={"duration_ms": duration_ms},
                )
            )
            if step.status == StepStatus.failed:
                errors.append(
                    DebugErrorRead(
                        id=f"agent-step-{step.id}",
                        timestamp=step.updated_at,
                        severity="error",
                        category="agent_tool_failure",
                        message=output.get("error") or f"{step.tool_name} failed",
                        project_id=session.project_id,
                        agent_session_id=session.id,
                        suggested_fix="Review tool input and retry the agent run.",
                    )
                )

        synthesis_ms = max(
            (session.updated_at - session.created_at).total_seconds() * 1000 - total_ms, 0
        )
        pipeline.append(
            PipelineStageRead(
                stage="agent_synthesis",
                label=PIPELINE_LABELS["agent_synthesis"],
                status="completed" if session.status.value == "completed" else session.status.value,
                duration_ms=round(synthesis_ms, 2) if synthesis_ms else None,
            )
        )
        timeline.append(
            TimelineEventRead(
                timestamp=session.updated_at,
                label="Agent synthesis completed",
                stage="agent_synthesis",
            )
        )

        if session.error_message:
            errors.append(
                DebugErrorRead(
                    id=f"agent-session-{session.id}",
                    timestamp=session.updated_at,
                    severity="error",
                    category="agent_run_failure",
                    message=session.error_message,
                    project_id=session.project_id,
                    agent_session_id=session.id,
                    suggested_fix="Check agent logs and reduce the research scope.",
                )
            )

        performance = self._build_performance(
            [
                ("Agent Planning", planning_stage.duration_ms or 0.0),
                *[(f"Tool: {item.tool_name}", item.duration_ms or 0.0) for item in tool_executions],
                ("Agent Synthesis", synthesis_ms or 0.0),
            ]
        )

        return AgentRunDebugRead(
            session_id=session.id,
            project_id=session.project_id,
            goal=session.goal,
            status=session.status.value,
            pipeline=pipeline,
            tool_executions=tool_executions,
            timeline=timeline,
            performance=performance,
            errors=errors,
            trace_id=linked_trace.id if linked_trace else None,
        )

    def get_project_overview(self, db: Session, user: User, project_id: UUID) -> ProjectDebugOverviewRead:
        project_service.get_project(db, user, project_id)
        traces = trace_service.list_project_traces(db, user, project_id, limit=10)
        trace_count = db.scalar(
            select(func.count())
            .select_from(AIResponseTrace)
            .where(AIResponseTrace.user_id == user.id, AIResponseTrace.project_id == project_id)
        ) or 0
        agent_run_count = db.scalar(
            select(func.count())
            .select_from(AgentSession)
            .where(AgentSession.user_id == user.id, AgentSession.project_id == project_id)
        ) or 0
        return ProjectDebugOverviewRead(
            project_id=project_id,
            recent_traces=[trace_service.to_trace_read(trace) for trace in traces],
            recent_errors=self.list_project_errors(db, user, project_id, limit=10),
            trace_count=int(trace_count),
            agent_run_count=int(agent_run_count),
        )

    def list_project_sessions(
        self, db: Session, user: User, project_id: UUID, limit: int = 25
    ) -> list[DebugSessionSummaryRead]:
        project_service.get_project(db, user, project_id)
        traces = trace_service.list_project_traces(db, user, project_id, limit=limit)
        return [
            DebugSessionSummaryRead(
                trace_id=trace.id,
                chat_message_id=trace.chat_message_id,
                question=trace.question[:180],
                surface=trace.surface.value,
                created_at=trace.created_at,
                total_ms=self._maybe_float(trace.total_ms),
                model=trace.llm_model,
            )
            for trace in traces
        ]

    def list_project_errors(
        self, db: Session, user: User, project_id: UUID, limit: int = 50
    ) -> list[DebugErrorRead]:
        project_service.get_project(db, user, project_id)
        errors: list[DebugErrorRead] = []

        failed_docs = db.scalars(
            select(Document).where(
                Document.user_id == user.id,
                Document.project_id == project_id,
                Document.status == DocumentStatus.failed,
            )
        ).all()
        for document in failed_docs:
            errors.append(
                DebugErrorRead(
                    id=f"doc-failed-{document.id}",
                    timestamp=document.updated_at,
                    severity="error",
                    category="document_processing_failure",
                    message=f"Document processing failed: {document.title}",
                    project_id=project_id,
                    document_id=document.id,
                    suggested_fix="Re-upload the document or inspect processing logs.",
                )
            )

        processing_logs = db.scalars(
            select(DocumentProcessingLog)
            .join(Document, DocumentProcessingLog.document_id == Document.id)
            .where(
                Document.user_id == user.id,
                Document.project_id == project_id,
                DocumentProcessingLog.event_type.in_(
                    [
                        ProcessingEventType.processing_failed,
                        ProcessingEventType.indexing_failed,
                        ProcessingEventType.knowledge_extraction_failed,
                    ]
                ),
            )
            .order_by(DocumentProcessingLog.created_at.desc())
            .limit(limit)
        ).all()
        for log in processing_logs:
            details = log.details or {}
            errors.append(
                DebugErrorRead(
                    id=f"proc-log-{log.id}",
                    timestamp=log.created_at,
                    severity="warning" if "ocr" in log.event_type.value else "error",
                    category=log.event_type.value,
                    message=details.get("error") or log.event_type.value.replace("_", " "),
                    project_id=project_id,
                    document_id=log.document_id,
                    suggested_fix=self._suggested_fix_for_event(log.event_type.value),
                )
            )

        failed_steps = db.scalars(
            select(AgentStep)
            .join(AgentSession, AgentStep.session_id == AgentSession.id)
            .where(AgentSession.user_id == user.id, AgentSession.project_id == project_id)
            .order_by(AgentStep.updated_at.desc())
            .limit(limit)
        ).all()
        for step in failed_steps:
            if step.status != StepStatus.failed:
                continue
            output = step.output_data or {}
            errors.append(
                DebugErrorRead(
                    id=f"agent-step-{step.id}",
                    timestamp=step.updated_at,
                    severity="error",
                    category="agent_tool_failure",
                    message=output.get("error") or f"{step.tool_name} failed",
                    project_id=project_id,
                    agent_session_id=step.session_id,
                    suggested_fix="Retry the agent run or inspect tool inputs.",
                )
            )

        errors.sort(key=lambda item: item.timestamp, reverse=True)
        return errors[:limit]

    def export_trace_debug(
        self, db: Session, user: User, trace_id: UUID, export_format: str
    ) -> Response:
        payload = self.get_trace_debug(db, user, trace_id).model_dump(mode="json")
        normalized = export_format.lower()
        if normalized == "json":
            return Response(
                content=json.dumps(payload, indent=2),
                media_type="application/json",
                headers={"Content-Disposition": f'attachment; filename="trace_debug_{trace_id}.json"'},
            )
        if normalized == "csv":
            return self._export_trace_csv(trace_id, payload)
        if normalized == "pdf":
            return self._export_trace_pdf(trace_id, payload)
        raise bad_request("Unsupported export format. Use json, csv, or pdf.")

    def _build_trace_debug(self, db: Session, trace: AIResponseTrace) -> TraceDebugRead:
        metadata = trace.debug_metadata or {}
        document_titles = self._document_titles(db, trace)

        pipeline = self._pipeline_from_metadata(metadata) or self._pipeline_from_trace(trace)
        timeline = self._timeline_from_metadata(metadata, trace)
        prompt_inspector = self._prompt_inspector_from_metadata(metadata, trace)
        model_observability = ModelObservabilityRead(
            provider=trace.llm_provider,
            model=trace.llm_model,
            embedding_model=trace.embedding_model,
            latency_ms=self._maybe_float(trace.total_ms),
            input_tokens=trace.input_tokens,
            output_tokens=trace.output_tokens,
            total_tokens=trace.total_tokens,
            estimated_cost_usd=self._maybe_float(trace.estimated_cost_usd),
            temperature=None,
            context_window_used=trace.total_tokens,
        )
        performance = self._performance_from_metadata(metadata, trace)
        retrieval_chunks = [
            RetrievalDebugChunkRead(
                id=chunk.id,
                trace_id=chunk.trace_id,
                document_id=chunk.document_id,
                chunk_id=chunk.chunk_id,
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                retrieved_rank=chunk.retrieved_rank,
                similarity_score=self._maybe_float(chunk.similarity_score),
                similarity_percent=self._maybe_float(chunk.similarity_percent),
                chunk_length=chunk.chunk_length,
                used_in_prompt=chunk.used_in_prompt,
                used_in_final_citation=chunk.used_in_final_citation,
                highlighted_passage=chunk.highlighted_passage,
                metadata=chunk.metadata_ or {},
                document_title=document_titles.get(str(chunk.document_id)),
                chunk_text_preview=chunk.highlighted_passage,
            )
            for chunk in trace.retrieval_chunks
        ]

        return TraceDebugRead(
            trace=trace_service.to_trace_read(trace),
            pipeline=pipeline,
            timeline=timeline,
            prompt_inspector=prompt_inspector,
            model_observability=model_observability,
            performance=performance,
            retrieval_chunks=retrieval_chunks,
            errors=[],
        )

    def _pipeline_from_metadata(self, metadata: dict) -> list[PipelineStageRead]:
        stages = metadata.get("pipeline") or []
        return [
            PipelineStageRead(
                stage=item.get("stage", "unknown"),
                label=item.get("label") or PIPELINE_LABELS.get(item.get("stage", ""), item.get("stage", "")),
                status=item.get("status", "completed"),
                duration_ms=item.get("duration_ms"),
                metadata=item.get("metadata", {}),
            )
            for item in stages
        ]

    def _pipeline_from_trace(self, trace: AIResponseTrace) -> list[PipelineStageRead]:
        retrieval_ms = self._maybe_float(trace.retrieval_ms) or 0.0
        llm_ms = self._maybe_float(trace.llm_ms) or 0.0
        citation_ms = max((self._maybe_float(trace.total_ms) or 0.0) - retrieval_ms - llm_ms, 0.0)
        return [
            PipelineStageRead(stage="user_question", label=PIPELINE_LABELS["user_question"], status="completed"),
            PipelineStageRead(stage="intent_detection", label=PIPELINE_LABELS["intent_detection"], status="completed"),
            PipelineStageRead(
                stage="vector_retrieval",
                label=PIPELINE_LABELS["vector_retrieval"],
                status="completed",
                duration_ms=retrieval_ms,
                metadata={"chunks": len(trace.retrieval_chunks)},
            ),
            PipelineStageRead(
                stage="retrieved_chunks",
                label=PIPELINE_LABELS["retrieved_chunks"],
                status="completed",
                metadata={"count": len(trace.retrieval_chunks)},
            ),
            PipelineStageRead(stage="prompt_construction", label=PIPELINE_LABELS["prompt_construction"], status="completed"),
            PipelineStageRead(
                stage="llm_request",
                label=PIPELINE_LABELS["llm_request"],
                status="completed" if llm_ms else "skipped",
                duration_ms=llm_ms or None,
            ),
            PipelineStageRead(stage="llm_response", label=PIPELINE_LABELS["llm_response"], status="completed"),
            PipelineStageRead(
                stage="citation_generation",
                label=PIPELINE_LABELS["citation_generation"],
                status="completed",
                duration_ms=citation_ms or None,
            ),
            PipelineStageRead(stage="final_answer", label=PIPELINE_LABELS["final_answer"], status="completed"),
        ]

    def _timeline_from_metadata(self, metadata: dict, trace: AIResponseTrace) -> list[TimelineEventRead]:
        events = metadata.get("timeline") or []
        if events:
            return [
                TimelineEventRead(
                    timestamp=datetime.fromisoformat(item["timestamp"])
                    if isinstance(item.get("timestamp"), str)
                    else trace.created_at,
                    label=item.get("label", ""),
                    stage=item.get("stage"),
                    metadata=item.get("metadata", {}),
                )
                for item in events
            ]
        return [
            TimelineEventRead(timestamp=trace.created_at, label="User question received", stage="user_question"),
            TimelineEventRead(
                timestamp=trace.created_at,
                label="Retrieval finished",
                stage="vector_retrieval",
                metadata={"duration_ms": self._maybe_float(trace.retrieval_ms)},
            ),
            TimelineEventRead(
                timestamp=trace.created_at,
                label="LLM response received",
                stage="llm_response",
                metadata={"duration_ms": self._maybe_float(trace.llm_ms)},
            ),
            TimelineEventRead(timestamp=trace.created_at, label="Final response delivered", stage="final_answer"),
        ]

    def _prompt_inspector_from_metadata(self, metadata: dict, trace: AIResponseTrace) -> PromptInspectorRead:
        prompt = metadata.get("prompt_inspector") or {}
        doc_ids = {str(chunk.document_id) for chunk in trace.retrieval_chunks if chunk.document_id}
        return PromptInspectorRead(
            system_prompt_summary=prompt.get("system_prompt_summary"),
            retrieved_context_preview=prompt.get("retrieved_context_preview"),
            document_count=int(prompt.get("document_count") or len(doc_ids)),
            chunk_count=int(prompt.get("chunk_count") or len(trace.retrieval_chunks)),
            estimated_context_tokens=prompt.get("estimated_context_tokens"),
            retrieval_query=prompt.get("retrieval_query"),
        )

    def _performance_from_metadata(self, metadata: dict, trace: AIResponseTrace) -> PerformanceProfilerRead:
        performance = metadata.get("performance") or {}
        if performance.get("segments"):
            segments = [
                PerformanceSegmentRead(
                    label=item["label"],
                    duration_ms=float(item["duration_ms"]),
                    percent=float(item["percent"]),
                )
                for item in performance["segments"]
            ]
            return PerformanceProfilerRead(
                segments=segments,
                total_ms=float(performance.get("total_ms") or self._maybe_float(trace.total_ms) or 0.0),
            )

        retrieval_ms = self._maybe_float(trace.retrieval_ms) or 0.0
        llm_ms = self._maybe_float(trace.llm_ms) or 0.0
        total_ms = self._maybe_float(trace.total_ms) or retrieval_ms + llm_ms
        citation_ms = max(total_ms - retrieval_ms - llm_ms, 0.0)
        return self._build_performance(
            [
                ("Retrieval", retrieval_ms),
                ("LLM Generation", llm_ms),
                ("Citation Generation", citation_ms),
            ],
            total_ms=total_ms,
        )

    def _build_performance(
        self, items: list[tuple[str, float]], total_ms: float | None = None
    ) -> PerformanceProfilerRead:
        computed_total = total_ms if total_ms is not None else sum(duration for _, duration in items)
        safe_total = computed_total or 1.0
        segments = [
            PerformanceSegmentRead(
                label=label,
                duration_ms=round(duration, 2),
                percent=round((duration / safe_total) * 100, 1),
            )
            for label, duration in items
            if duration > 0 or computed_total == 0
        ]
        return PerformanceProfilerRead(segments=segments, total_ms=round(computed_total, 2))

    def _document_titles(self, db: Session, trace: AIResponseTrace) -> dict[str, str]:
        doc_ids = {chunk.document_id for chunk in trace.retrieval_chunks if chunk.document_id}
        if not doc_ids:
            return {}
        rows = db.execute(
            select(Document.id, Document.title).where(Document.id.in_(doc_ids))
        ).all()
        return {str(doc_id): title for doc_id, title in rows}

    def _step_duration_ms(self, step: AgentStep) -> float | None:
        output = step.output_data or {}
        if output.get("duration_ms") is not None:
            return float(output["duration_ms"])
        delta = (step.updated_at - step.created_at).total_seconds() * 1000
        return round(delta, 2) if delta > 0 else None

    def _summarize_payload(self, payload: dict | None) -> str | None:
        if not payload:
            return None
        text = json.dumps(payload, default=str)
        return text[:240] + ("…" if len(text) > 240 else "")

    def _suggested_fix_for_event(self, event_type: str) -> str:
        if "ocr" in event_type:
            return "Re-run OCR or upload a clearer source document."
        if "indexing" in event_type:
            return "Reindex the document and verify embeddings were generated."
        if "extraction" in event_type:
            return "Check document format and retry knowledge extraction."
        return "Inspect processing logs for more detail."

    def _export_trace_csv(self, trace_id: UUID, payload: dict) -> StreamingResponse:
        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["section", "key", "value"])
        writer.writerow(["trace", "id", trace_id])
        for stage in payload.get("pipeline", []):
            writer.writerow(["pipeline", stage.get("stage"), stage.get("duration_ms")])
        for chunk in payload.get("retrieval_chunks", []):
            writer.writerow(
                [
                    "retrieval",
                    chunk.get("document_title"),
                    chunk.get("similarity_score"),
                ]
            )
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="trace_debug_{trace_id}.csv"'},
        )

    def _export_trace_pdf(self, trace_id: UUID, payload: dict) -> Response:
        doc = fitz.open()
        page = doc.new_page()
        lines = [
            "InsightForge AI Debug Trace",
            f"Trace ID: {trace_id}",
            "",
            f"Question: {payload['trace']['question'][:200]}",
            f"Model: {payload['model_observability']['provider']} / {payload['model_observability']['model']}",
            f"Total ms: {payload['performance']['total_ms']}",
            "",
            "Pipeline:",
        ]
        for stage in payload.get("pipeline", []):
            lines.append(f"- {stage['label']}: {stage['status']} ({stage.get('duration_ms')} ms)")
        page.insert_text((48, 48), "\n".join(lines), fontsize=11)
        pdf_bytes = doc.tobytes()
        doc.close()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="trace_debug_{trace_id}.pdf"'},
        )

    def _maybe_float(self, value) -> float | None:
        if value is None:
            return None
        return float(value)


debug_service = DebugService()
