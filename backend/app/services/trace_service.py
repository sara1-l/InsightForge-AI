from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import not_found
from app.core.config import settings
from app.models.ai_trace import AISurface
from app.models.ai_trace import AIRetrievalChunk, AIResponseTrace
from app.models.document import Document
from app.models.user import User
from app.schemas.traces import (
    AIResponseTraceCreate,
    AIResponseTraceRead,
    AIRetrievalChunkCreate,
    ExplainabilityOverviewRead,
    ExplainabilitySeriesPoint,
    TraceDocumentSummaryRead,
)
from app.llm.types import LLMResponse


class TraceService:
    def create_chat_trace(
        self,
        db: Session,
        *,
        user_id: UUID,
        project_id: UUID,
        document_id: UUID | None,
        chat_session_id: UUID,
        chat_message_id: UUID,
        question: str,
        final_answer: str,
        retrieval_chunks: list[dict],
        citations: list[dict],
        llm_response: LLMResponse | None,
        llm_provider: str | None = None,
        llm_model: str | None = None,
        retrieval_ms: float,
        llm_ms: float,
        total_ms: float,
        debug_metadata: dict | None = None,
    ) -> AIResponseTrace:
        citation_chunk_ids = {
            str(citation.get("chunk_id"))
            for citation in citations
            if citation.get("chunk_id") is not None
        }
        payload = AIResponseTraceCreate(
            user_id=user_id,
            project_id=project_id,
            document_id=document_id,
            chat_session_id=chat_session_id,
            chat_message_id=chat_message_id,
            surface=AISurface.chat,
            question=question,
            final_answer=final_answer,
            llm_provider=llm_response.provider if llm_response else (llm_provider or settings.llm_provider),
            llm_model=llm_response.model if llm_response else llm_model,
            embedding_model=settings.embedding_model,
            retrieval_ms=retrieval_ms,
            llm_ms=llm_ms,
            total_ms=total_ms,
            input_tokens=llm_response.input_tokens if llm_response else None,
            output_tokens=llm_response.output_tokens if llm_response else None,
            total_tokens=llm_response.total_tokens if llm_response else None,
            estimated_cost_usd=llm_response.estimated_cost_usd if llm_response else None,
            confidence_score=self._confidence_score(retrieval_chunks),
            evidence_strength_score=self._evidence_strength_score(retrieval_chunks),
            citation_coverage_score=self._citation_coverage_score(
                retrieval_chunks, citation_chunk_ids
            ),
        )
        chunk_payloads = [
            AIRetrievalChunkCreate(
                document_id=chunk.get("document_id"),
                chunk_id=chunk.get("chunk_id"),
                chunk_index=chunk.get("chunk_index", 0),
                page_number=chunk.get("page_number"),
                retrieved_rank=chunk.get("rank", index + 1),
                similarity_score=chunk.get("similarity_score"),
                similarity_percent=chunk.get("similarity_percent"),
                chunk_length=chunk.get("chunk_length", chunk.get("char_count")),
                used_in_prompt=True,
                used_in_final_citation=str(chunk.get("chunk_id")) in citation_chunk_ids,
                highlighted_passage=chunk.get("highlighted_passage", chunk.get("chunk_text", "")[:320]),
                metadata=chunk.get("metadata", {}),
            )
            for index, chunk in enumerate(retrieval_chunks)
        ]
        return self.create_trace(db, payload, chunk_payloads, debug_metadata=debug_metadata)

    def create_trace(
        self,
        db: Session,
        payload: AIResponseTraceCreate,
        retrieval_chunks: list[AIRetrievalChunkCreate],
        debug_metadata: dict | None = None,
    ) -> AIResponseTrace:
        trace = AIResponseTrace(
            user_id=payload.user_id,
            project_id=payload.project_id,
            document_id=payload.document_id,
            chat_session_id=payload.chat_session_id,
            chat_message_id=payload.chat_message_id,
            agent_session_id=payload.agent_session_id,
            report_id=payload.report_id,
            surface=payload.surface,
            question=payload.question,
            final_answer=payload.final_answer,
            llm_provider=payload.llm_provider,
            llm_model=payload.llm_model,
            embedding_model=payload.embedding_model,
            retrieval_ms=payload.retrieval_ms,
            llm_ms=payload.llm_ms,
            total_ms=payload.total_ms,
            input_tokens=payload.input_tokens,
            output_tokens=payload.output_tokens,
            total_tokens=payload.total_tokens,
            estimated_cost_usd=payload.estimated_cost_usd,
            confidence_score=payload.confidence_score,
            evidence_strength_score=payload.evidence_strength_score,
            citation_coverage_score=payload.citation_coverage_score,
            debug_metadata=debug_metadata,
        )
        db.add(trace)
        db.flush()

        for chunk in retrieval_chunks:
            db.add(
                AIRetrievalChunk(
                    trace_id=trace.id,
                    document_id=chunk.document_id,
                    chunk_id=chunk.chunk_id,
                    chunk_index=chunk.chunk_index,
                    page_number=chunk.page_number,
                    retrieved_rank=chunk.retrieved_rank,
                    similarity_score=chunk.similarity_score,
                    similarity_percent=chunk.similarity_percent,
                    chunk_length=chunk.chunk_length,
                    used_in_prompt=chunk.used_in_prompt,
                    used_in_final_citation=chunk.used_in_final_citation,
                    highlighted_passage=chunk.highlighted_passage,
                    metadata_=chunk.metadata,
                )
            )
        db.flush()
        return trace

    def get_trace(self, db: Session, user: User, trace_id: UUID) -> AIResponseTrace:
        trace = db.scalar(
            select(AIResponseTrace)
            .options(selectinload(AIResponseTrace.retrieval_chunks))
            .where(AIResponseTrace.id == trace_id, AIResponseTrace.user_id == user.id)
        )
        if trace is None:
            raise not_found("Trace")
        return trace

    def _confidence_score(self, retrieval_chunks: list[dict]) -> float:
        if not retrieval_chunks:
            return 0.0
        top_score = retrieval_chunks[0].get("similarity_score", 0.0) or 0.0
        return round(float(top_score), 6)

    def _evidence_strength_score(self, retrieval_chunks: list[dict]) -> float:
        if not retrieval_chunks:
            return 0.0
        top = retrieval_chunks[:3]
        avg = sum((chunk.get("similarity_score", 0.0) or 0.0) for chunk in top) / len(top)
        return round(float(avg), 6)

    def _citation_coverage_score(
        self, retrieval_chunks: list[dict], citation_chunk_ids: set[str]
    ) -> float:
        if not retrieval_chunks:
            return 0.0
        used = sum(
            1 for chunk in retrieval_chunks if str(chunk.get("chunk_id")) in citation_chunk_ids
        )
        return round(used / len(retrieval_chunks), 6)

    def get_trace_for_chat_message(
        self, db: Session, user: User, chat_message_id: UUID
    ) -> AIResponseTrace:
        trace = db.scalar(
            select(AIResponseTrace)
            .options(selectinload(AIResponseTrace.retrieval_chunks))
            .where(
                AIResponseTrace.chat_message_id == chat_message_id,
                AIResponseTrace.user_id == user.id,
            )
        )
        if trace is None:
            raise not_found("Trace")
        return trace

    def list_project_traces(
        self, db: Session, user: User, project_id: UUID, limit: int = 20
    ) -> list[AIResponseTrace]:
        return list(
            db.scalars(
                select(AIResponseTrace)
                .options(selectinload(AIResponseTrace.retrieval_chunks))
                .where(
                    AIResponseTrace.user_id == user.id,
                    AIResponseTrace.project_id == project_id,
                )
                .order_by(AIResponseTrace.created_at.desc())
                .limit(limit)
            ).all()
        )

    def get_project_explainability_overview(
        self, db: Session, user: User, project_id: UUID
    ) -> ExplainabilityOverviewRead:
        traces = self.list_project_traces(db, user, project_id, limit=25)
        all_project_traces = list(
            db.scalars(
                select(AIResponseTrace)
                .where(
                    AIResponseTrace.user_id == user.id,
                    AIResponseTrace.project_id == project_id,
                )
                .order_by(AIResponseTrace.created_at.desc())
            ).all()
        )

        totals = db.execute(
            select(
                func.count(AIResponseTrace.id),
                func.avg(AIResponseTrace.confidence_score),
                func.avg(AIResponseTrace.evidence_strength_score),
                func.avg(AIResponseTrace.citation_coverage_score),
                func.avg(AIResponseTrace.total_ms),
                func.avg(AIResponseTrace.estimated_cost_usd),
            ).where(
                AIResponseTrace.user_id == user.id,
                AIResponseTrace.project_id == project_id,
            )
        ).one()

        chunk_rows = db.execute(
            select(
                AIRetrievalChunk.document_id,
                Document.title,
                func.count(AIRetrievalChunk.id),
                func.avg(AIRetrievalChunk.similarity_score),
            )
            .join(AIResponseTrace, AIRetrievalChunk.trace_id == AIResponseTrace.id)
            .join(Document, AIRetrievalChunk.document_id == Document.id)
            .where(
                AIResponseTrace.user_id == user.id,
                AIResponseTrace.project_id == project_id,
                AIRetrievalChunk.used_in_final_citation.is_(True),
            )
            .group_by(AIRetrievalChunk.document_id, Document.title)
            .order_by(func.count(AIRetrievalChunk.id).desc(), Document.title.asc())
            .limit(8)
        ).all()

        confidence_by_document: dict[UUID, list[float]] = defaultdict(list)
        for trace in traces:
            if trace.confidence_score is None:
                continue
            seen_document_ids = {
                chunk.document_id
                for chunk in trace.retrieval_chunks
                if chunk.document_id is not None and chunk.used_in_final_citation
            }
            for document_id in seen_document_ids:
                confidence_by_document[document_id].append(float(trace.confidence_score))

        return ExplainabilityOverviewRead(
            trace_count=int(totals[0] or 0),
            average_confidence_score=self._maybe_float(totals[1]),
            average_evidence_strength_score=self._maybe_float(totals[2]),
            average_citation_coverage_score=self._maybe_float(totals[3]),
            average_latency_ms=self._maybe_float(totals[4]),
            average_cost_usd=self._maybe_float(totals[5]),
            latest_traces=[self.to_trace_read(trace) for trace in traces],
            confidence_history=[
                ExplainabilitySeriesPoint(
                    trace_id=trace.id,
                    created_at=trace.created_at,
                    confidence_score=self._maybe_float(trace.confidence_score),
                    evidence_strength_score=self._maybe_float(trace.evidence_strength_score),
                    citation_coverage_score=self._maybe_float(trace.citation_coverage_score),
                )
                for trace in reversed(all_project_traces[:20])
            ],
            most_cited_documents=[
                TraceDocumentSummaryRead(
                    document_id=document_id,
                    document_title=document_title,
                    citation_count=int(citation_count or 0),
                    average_similarity_score=self._maybe_float(avg_similarity),
                    average_confidence_score=(
                        round(
                            sum(confidence_by_document.get(document_id, []))
                            / len(confidence_by_document[document_id]),
                            6,
                        )
                        if confidence_by_document.get(document_id)
                        else None
                    ),
                )
                for document_id, document_title, citation_count, avg_similarity in chunk_rows
            ],
        )

    def to_trace_read(self, trace: AIResponseTrace) -> AIResponseTraceRead:
        return AIResponseTraceRead.model_validate(
            {
                "id": trace.id,
                "user_id": trace.user_id,
                "project_id": trace.project_id,
                "document_id": trace.document_id,
                "chat_session_id": trace.chat_session_id,
                "chat_message_id": trace.chat_message_id,
                "agent_session_id": trace.agent_session_id,
                "report_id": trace.report_id,
                "surface": trace.surface,
                "question": trace.question,
                "final_answer": trace.final_answer,
                "llm_provider": trace.llm_provider,
                "llm_model": trace.llm_model,
                "embedding_model": trace.embedding_model,
                "retrieval_ms": self._maybe_float(trace.retrieval_ms),
                "llm_ms": self._maybe_float(trace.llm_ms),
                "total_ms": self._maybe_float(trace.total_ms),
                "input_tokens": trace.input_tokens,
                "output_tokens": trace.output_tokens,
                "total_tokens": trace.total_tokens,
                "estimated_cost_usd": self._maybe_float(trace.estimated_cost_usd),
                "confidence_score": self._maybe_float(trace.confidence_score),
                "evidence_strength_score": self._maybe_float(trace.evidence_strength_score),
                "citation_coverage_score": self._maybe_float(trace.citation_coverage_score),
                "created_at": trace.created_at,
                "retrieval_chunks": [
                    {
                        "id": chunk.id,
                        "trace_id": chunk.trace_id,
                        "document_id": chunk.document_id,
                        "chunk_id": chunk.chunk_id,
                        "chunk_index": chunk.chunk_index,
                        "page_number": chunk.page_number,
                        "retrieved_rank": chunk.retrieved_rank,
                        "similarity_score": self._maybe_float(chunk.similarity_score),
                        "similarity_percent": self._maybe_float(chunk.similarity_percent),
                        "chunk_length": chunk.chunk_length,
                        "used_in_prompt": chunk.used_in_prompt,
                        "used_in_final_citation": chunk.used_in_final_citation,
                        "highlighted_passage": chunk.highlighted_passage,
                        "metadata": chunk.metadata_,
                    }
                    for chunk in trace.retrieval_chunks
                ],
            }
        )

    def _maybe_float(self, value) -> float | None:
        return float(value) if value is not None else None


trace_service = TraceService()
