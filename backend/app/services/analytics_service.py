from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from io import BytesIO, StringIO
from uuid import UUID

import fitz
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import bad_request
from app.models.ai_trace import AIRetrievalChunk, AIResponseTrace
from app.models.chat import ChatMessage, ChatSession
from app.models.discovery import DiscoveryImport, DiscoverySearch
from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.document_knowledge import DocumentKnowledge, KnowledgeStatus
from app.models.research_agent import AgentSession
from app.models.research_project import ResearchProject
from app.models.research_report import ResearchReport
from app.models.user import User
from app.models.workspace import ActivityLog, Bookmark, ReadingState, ReadingStatus, WorkspaceNote
from app.schemas.analytics import (
    AnalyticsCategoryValue,
    AnalyticsCountPoint,
    AnalyticsMetricPoint,
    AnalyticsOverviewRead,
    DocumentAnalyticsItemRead,
    DocumentAnalyticsResponseRead,
    ModelAnalyticsItemRead,
    ModelAnalyticsRead,
    ProjectAnalyticsRead,
    ProjectHealthRead,
    SearchAnalyticsRead,
    TimelineAnalyticsRead,
    TimelineEventRead,
    UserAnalyticsRead,
    UserInsightsRead,
)
from app.services.project_service import project_service


class AnalyticsService:
    def get_overview(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> AnalyticsOverviewRead:
        traces = self._get_traces(db, user, project_id)
        retrieval_chunks = self._get_retrieval_chunks(db, user, project_id)
        discovery_imports_count = self._count_discovery_imports(db, user, project_id)
        reports_count = self._count_reports(db, user, project_id)
        daily_usage = self._daily_count_points(traces)
        question_counter = Counter(trace.question.strip() for trace in traces if trace.question.strip())
        document_usage_counter = Counter()
        document_titles = self._document_title_map(db, user, project_id)
        for chunk in retrieval_chunks:
            if chunk.document_id:
                document_usage_counter[str(chunk.document_id)] += 1

        total_ai_responses = len(traces)
        total_ai_questions = len({trace.chat_message_id for trace in traces if trace.chat_message_id})
        total_tokens = sum(trace.total_tokens or 0 for trace in traces)
        total_cost = round(sum(float(trace.estimated_cost_usd or 0) for trace in traces), 6)

        return AnalyticsOverviewRead(
            total_ai_questions=total_ai_questions,
            total_ai_responses=total_ai_responses,
            average_confidence=self._avg(
                [self._f(trace.confidence_score) for trace in traces if trace.confidence_score is not None]
            ),
            average_evidence_strength=self._avg(
                [
                    self._f(trace.evidence_strength_score)
                    for trace in traces
                    if trace.evidence_strength_score is not None
                ]
            ),
            average_citation_coverage=self._avg(
                [
                    self._f(trace.citation_coverage_score)
                    for trace in traces
                    if trace.citation_coverage_score is not None
                ]
            ),
            average_retrieval_similarity=self._avg(
                [
                    self._f(chunk.similarity_score)
                    for chunk in retrieval_chunks
                    if chunk.similarity_score is not None
                ]
            ),
            average_latency_ms=self._avg(
                [self._f(trace.retrieval_ms) for trace in traces if trace.retrieval_ms is not None]
            ),
            average_response_time_ms=self._avg(
                [self._f(trace.total_ms) for trace in traces if trace.total_ms is not None]
            ),
            total_tokens_used=total_tokens,
            estimated_total_cost_usd=total_cost,
            reports_generated=reports_count,
            discovery_imports=discovery_imports_count,
            daily_ai_usage=daily_usage,
            questions_per_day=daily_usage,
            token_usage_trend=self._daily_metric_points(
                traces, lambda items: float(sum(trace.total_tokens or 0 for trace in items))
            ),
            confidence_trend=self._daily_metric_points(
                traces,
                lambda items: self._avg(
                    [
                        self._f(trace.confidence_score)
                        for trace in items
                        if trace.confidence_score is not None
                    ]
                )
                or 0.0,
            ),
            latency_trend=self._daily_metric_points(
                traces,
                lambda items: self._avg(
                    [self._f(trace.total_ms) for trace in items if trace.total_ms is not None]
                )
                or 0.0,
            ),
            cost_trend=self._daily_metric_points(
                traces,
                lambda items: float(sum(self._f(trace.estimated_cost_usd) for trace in items)),
            ),
            document_usage=self._top_category_values(
                {
                    document_titles.get(doc_id, "Unknown document"): count
                    for doc_id, count in document_usage_counter.items()
                }
            ),
            most_asked_topics=self._top_category_values(dict(question_counter), limit=8),
            most_used_documents=self._top_category_values(
                {
                    document_titles.get(doc_id, "Unknown document"): count
                    for doc_id, count in document_usage_counter.items()
                },
                limit=8,
            ),
            scoreboard=self._build_scoreboard(db, user, project_id, traces, retrieval_chunks),
        )

    def get_project_analytics(
        self, db: Session, user: User, project_id: UUID
    ) -> ProjectAnalyticsRead:
        project = project_service.get_project(db, user, project_id)
        traces = self._get_traces(db, user, project_id)
        documents = self._get_documents(db, user, project_id)
        retrieval_chunks = self._get_retrieval_chunks(db, user, project_id)
        health = self._compute_project_health(documents, traces)
        searches = self._get_discovery_searches(db, user, project_id)

        matching_document_counts = [
            len({chunk.document_id for chunk in trace.retrieval_chunks if chunk.document_id})
            for trace in traces
            if trace.retrieval_chunks
        ]
        return ProjectAnalyticsRead(
            project_id=project.id,
            project_name=project.name,
            health=health,
            search_analytics=SearchAnalyticsRead(
                most_common_queries=self._top_category_values(
                    Counter(search.query for search in searches if search.query), limit=8
                ),
                recent_queries=[search.query for search in searches[:8]],
                query_frequency=self._top_category_values(
                    Counter(search.topic for search in searches if search.topic), limit=8
                ),
                average_retrieval_score=self._avg(
                    [
                        self._f(chunk.similarity_score)
                        for chunk in retrieval_chunks
                        if chunk.similarity_score is not None
                    ]
                ),
                average_matching_documents=self._avg(
                    [float(count) for count in matching_document_counts]
                ),
            ),
        )

    def get_document_analytics(
        self, db: Session, user: User, project_id: UUID
    ) -> DocumentAnalyticsResponseRead:
        project_service.get_project(db, user, project_id)
        documents = self._get_documents(db, user, project_id)
        traces = self._get_traces(db, user, project_id)
        reading_statuses = {
            str(item.document_id): item
            for item in db.scalars(
                select(ReadingStatus)
                .join(Document, ReadingStatus.document_id == Document.id)
                .where(Document.project_id == project_id, ReadingStatus.user_id == user.id)
            ).all()
        }

        retrieval_by_document: dict[str, list[AIRetrievalChunk]] = defaultdict(list)
        confidence_by_document: dict[str, list[float]] = defaultdict(list)
        last_used_by_document: dict[str, datetime] = {}

        for trace in traces:
            seen_docs_in_trace: set[str] = set()
            for chunk in trace.retrieval_chunks:
                if chunk.document_id is None:
                    continue
                doc_key = str(chunk.document_id)
                retrieval_by_document[doc_key].append(chunk)
                if doc_key not in seen_docs_in_trace and trace.confidence_score is not None:
                    confidence_by_document[doc_key].append(self._f(trace.confidence_score))
                    seen_docs_in_trace.add(doc_key)
                current_last = last_used_by_document.get(doc_key)
                if current_last is None or trace.created_at > current_last:
                    last_used_by_document[doc_key] = trace.created_at

        items: list[DocumentAnalyticsItemRead] = []
        for document in documents:
            doc_key = str(document.id)
            chunks = retrieval_by_document.get(doc_key, [])
            cited_chunks = [chunk for chunk in chunks if chunk.used_in_final_citation]
            trust_score = self._compute_document_trust_score(document, confidence_by_document.get(doc_key, []))
            reading_status = reading_statuses.get(doc_key)
            items.append(
                DocumentAnalyticsItemRead(
                    document_id=document.id,
                    document_title=document.title,
                    status=document.status.value,
                    times_retrieved=len(chunks),
                    times_cited=len(cited_chunks),
                    average_similarity=self._avg(
                        [self._f(chunk.similarity_score) for chunk in chunks if chunk.similarity_score is not None]
                    ),
                    average_confidence=self._avg(confidence_by_document.get(doc_key, [])),
                    last_used_at=last_used_by_document.get(doc_key),
                    trust_score=trust_score,
                    ocr_quality=self._document_ocr_quality(document),
                    metadata_quality=self._document_metadata_quality(document),
                    embedding_status="Available" if document.chunks else "Missing",
                    reading_status=reading_status.status.value if reading_status else "not_started",
                )
            )

        items.sort(key=lambda item: (-item.times_retrieved, -item.trust_score, item.document_title.lower()))
        return DocumentAnalyticsResponseRead(documents=items)

    def get_user_analytics(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> UserAnalyticsRead:
        traces = self._get_traces(db, user, project_id)
        searches = self._get_discovery_searches(db, user, project_id)
        activities = self._get_activity_logs(db, user, project_id)
        projects = db.scalars(
            select(ResearchProject).where(ResearchProject.user_id == user.id)
        ).all()
        sessions = db.scalars(
            select(ChatSession).where(
                ChatSession.user_id == user.id,
                *( [ChatSession.project_id == project_id] if project_id else [] ),
            )
        ).all()

        messages_by_session = defaultdict(list)
        if sessions:
            session_ids = [session.id for session in sessions]
            for message in db.scalars(
                select(ChatMessage).where(ChatMessage.session_id.in_(session_ids))
            ).all():
                messages_by_session[str(message.session_id)].append(message)

        most_active_day = None
        if activities:
            day_counter = Counter(log.created_at.date().isoformat() for log in activities)
            most_active_day = day_counter.most_common(1)[0][0]

        surface_counter = Counter(trace.surface.value for trace in traces)
        project_activity_counter = Counter(
            str(activity.project_id) for activity in activities if activity.project_id is not None
        )
        project_name_map = {str(project.id): project.name for project in projects}
        avg_chat_length = self._avg(
            [float(len(messages)) for messages in messages_by_session.values() if messages]
        )
        avg_tokens_per_conversation = self._avg(
            [
                float(sum(trace.total_tokens or 0 for trace in traces if trace.chat_session_id == session.id))
                for session in sessions
            ]
        )

        return UserAnalyticsRead(
            insights=UserInsightsRead(
                most_active_day=most_active_day,
                favorite_ai_tool=surface_counter.most_common(1)[0][0] if surface_counter else None,
                most_used_search_query=(
                    Counter(search.query for search in searches if search.query).most_common(1)[0][0]
                    if searches
                    else None
                ),
                average_chat_length=avg_chat_length,
                average_tokens_per_conversation=avg_tokens_per_conversation,
                most_active_project=(
                    project_name_map.get(project_activity_counter.most_common(1)[0][0])
                    if project_activity_counter
                    else None
                ),
                recent_activity=[
                    {
                        "id": str(log.id),
                        "title": log.title,
                        "type": log.activity_type.value,
                        "created_at": log.created_at.isoformat(),
                    }
                    for log in activities[:10]
                ],
            )
        )

    def get_model_analytics(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> ModelAnalyticsRead:
        traces = self._get_traces(db, user, project_id)
        model_groups: dict[tuple[str, str], list[AIResponseTrace]] = defaultdict(list)
        provider_counter = Counter()
        for trace in traces:
            provider = trace.llm_provider or "unknown"
            model = trace.llm_model or "unknown"
            provider_counter[provider] += 1
            model_groups[(provider, model)].append(trace)

        models = [
            ModelAnalyticsItemRead(
                provider=provider,
                model=model,
                usage_count=len(items),
                average_tokens=self._avg([float(item.total_tokens or 0) for item in items]),
                average_cost_usd=self._avg([self._f(item.estimated_cost_usd) for item in items]),
                average_latency_ms=self._avg([self._f(item.total_ms) for item in items if item.total_ms is not None]),
            )
            for (provider, model), items in sorted(
                model_groups.items(), key=lambda entry: len(entry[1]), reverse=True
            )
        ]

        most_used_model = f"{models[0].provider} / {models[0].model}" if models else None
        return ModelAnalyticsRead(
            most_used_model=most_used_model,
            provider_distribution=self._top_category_values(dict(provider_counter), limit=10),
            models=models,
        )

    def get_timeline(
        self, db: Session, user: User, project_id: UUID | None = None, limit: int = 100
    ) -> TimelineAnalyticsRead:
        events: list[TimelineEventRead] = []
        for log in self._get_activity_logs(db, user, project_id, limit=limit):
            events.append(
                TimelineEventRead(
                    id=f"activity-{log.id}",
                    kind=log.activity_type.value,
                    title=log.title,
                    description=log.description,
                    created_at=log.created_at,
                    metadata=log.metadata_ or {},
                )
            )
        for trace in self._get_traces(db, user, project_id)[:limit]:
            events.append(
                TimelineEventRead(
                    id=f"trace-{trace.id}",
                    kind="ai_trace",
                    title=f"AI response via {trace.surface.value}",
                    description=trace.question[:180],
                    created_at=trace.created_at,
                    metadata={
                        "provider": trace.llm_provider,
                        "model": trace.llm_model,
                        "tokens": trace.total_tokens,
                    },
                )
            )
        events.sort(key=lambda item: item.created_at, reverse=True)
        return TimelineAnalyticsRead(events=events[:limit])

    def export_project_analytics(
        self, db: Session, user: User, project_id: UUID, export_format: str
    ) -> Response:
        overview = self.get_overview(db, user, project_id)
        project = self.get_project_analytics(db, user, project_id)
        documents = self.get_document_analytics(db, user, project_id)
        payload = {
            "overview": overview.model_dump(mode="json"),
            "project": project.model_dump(mode="json"),
            "documents": documents.model_dump(mode="json"),
        }
        normalized = export_format.lower()
        if normalized == "json":
            return Response(
                content=json.dumps(payload, indent=2),
                media_type="application/json",
                headers={
                    "Content-Disposition": f'attachment; filename="project_analytics_{project_id}.json"'
                },
            )
        if normalized == "csv":
            return self._export_csv(project_id, documents)
        if normalized == "pdf":
            return self._export_pdf(project_id, payload)
        raise bad_request("Unsupported export format. Use json, csv, or pdf.")

    def _export_csv(
        self, project_id: UUID, documents: DocumentAnalyticsResponseRead
    ) -> StreamingResponse:
        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "document_id",
                "document_title",
                "times_retrieved",
                "times_cited",
                "average_similarity",
                "average_confidence",
                "trust_score",
                "last_used_at",
            ]
        )
        for item in documents.documents:
            writer.writerow(
                [
                    item.document_id,
                    item.document_title,
                    item.times_retrieved,
                    item.times_cited,
                    item.average_similarity,
                    item.average_confidence,
                    item.trust_score,
                    item.last_used_at.isoformat() if item.last_used_at else "",
                ]
            )
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="project_analytics_{project_id}.csv"'
            },
        )

    def _export_pdf(self, project_id: UUID, payload: dict) -> Response:
        doc = fitz.open()
        page = doc.new_page()
        lines = [
            "InsightForge AI Analytics",
            f"Project: {project_id}",
            "",
            f"Total AI Responses: {payload['overview']['total_ai_responses']}",
            f"Average Confidence: {payload['overview']['average_confidence']}",
            f"Total Tokens: {payload['overview']['total_tokens_used']}",
            f"Estimated Cost USD: {payload['overview']['estimated_total_cost_usd']}",
            "",
            "Top Documents:",
        ]
        for item in payload["documents"]["documents"][:10]:
            lines.append(
                f"- {item['document_title']}: retrieved {item['times_retrieved']}x, cited {item['times_cited']}x, trust {item['trust_score']}"
            )
        page.insert_text((48, 48), "\n".join(lines), fontsize=11)
        pdf_bytes = doc.tobytes()
        doc.close()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="project_analytics_{project_id}.pdf"'
            },
        )

    def _build_scoreboard(
        self,
        db: Session,
        user: User,
        project_id: UUID | None,
        traces: list[AIResponseTrace],
        retrieval_chunks: list[AIRetrievalChunk],
    ) -> list[AnalyticsCategoryValue]:
        filters = []
        if project_id is not None:
            filters.append(Document.project_id == project_id)
        filters.append(Document.user_id == user.id)
        documents_indexed = db.scalar(
            select(func.count()).select_from(Document).where(*filters, Document.status == DocumentStatus.completed)
        ) or 0
        reports = self._count_reports(db, user, project_id)
        agent_runs = db.scalar(
            select(func.count()).select_from(AgentSession).where(
                AgentSession.user_id == user.id,
                *( [AgentSession.project_id == project_id] if project_id else [] ),
            )
        ) or 0
        notes = db.scalar(
            select(func.count()).select_from(WorkspaceNote).where(
                WorkspaceNote.user_id == user.id,
                *( [WorkspaceNote.project_id == project_id] if project_id else [] ),
            )
        ) or 0
        bookmarks = db.scalar(
            select(func.count()).select_from(Bookmark).where(
                Bookmark.user_id == user.id,
                *( [Bookmark.project_id == project_id] if project_id else [] ),
            )
        ) or 0
        discovery_imports = self._count_discovery_imports(db, user, project_id)
        return [
            AnalyticsCategoryValue(label="Documents Indexed", value=float(documents_indexed)),
            AnalyticsCategoryValue(label="Reports", value=float(reports)),
            AnalyticsCategoryValue(label="Research Sessions", value=float(len(traces))),
            AnalyticsCategoryValue(label="Agent Runs", value=float(agent_runs)),
            AnalyticsCategoryValue(label="Bookmarks", value=float(bookmarks)),
            AnalyticsCategoryValue(label="Notes", value=float(notes)),
            AnalyticsCategoryValue(
                label="Citations",
                value=float(sum(1 for chunk in retrieval_chunks if chunk.used_in_final_citation)),
            ),
            AnalyticsCategoryValue(label="Discovery Imports", value=float(discovery_imports)),
        ]

    def _compute_project_health(
        self, documents: list[Document], traces: list[AIResponseTrace]
    ) -> ProjectHealthRead:
        total_docs = len(documents)
        indexed = sum(1 for doc in documents if doc.status == DocumentStatus.completed and doc.chunks)
        ocr_success = sum(1 for doc in documents if doc.status == DocumentStatus.completed and doc.extracted_text)
        metadata_rates = [self._metadata_ratio(doc) for doc in documents] or [0.0]
        missing_summaries = sum(
            1
            for doc in documents
            if doc.status == DocumentStatus.completed
            and (doc.knowledge is None or doc.knowledge.status != KnowledgeStatus.completed)
        )
        missing_embeddings = sum(
            1 for doc in documents if doc.status == DocumentStatus.completed and not doc.chunks
        )
        filename_counts = Counter(doc.original_filename for doc in documents)
        duplicates = sum(count - 1 for count in filename_counts.values() if count > 1)
        avg_confidence = self._avg(
            [self._f(trace.confidence_score) for trace in traces if trace.confidence_score is not None]
        )
        avg_coverage = self._avg(
            [
                self._f(trace.citation_coverage_score)
                for trace in traces
                if trace.citation_coverage_score is not None
            ]
        )
        total = max(total_docs, 1)
        score = (
            0.2 * (indexed / total)
            + 0.15 * (ocr_success / total)
            + 0.15 * ((total_docs - missing_embeddings) / total)
            + 0.15 * (sum(metadata_rates) / len(metadata_rates))
            + 0.2 * (avg_confidence or 0.0)
            + 0.15 * (avg_coverage or 0.0)
        )
        score -= min(0.15, duplicates * 0.03)
        score = max(0.0, min(1.0, score))
        recommendations: list[str] = []
        if duplicates:
            recommendations.append(f"{duplicates} duplicate documents detected.")
        if missing_summaries:
            recommendations.append(f"{missing_summaries} documents are missing summaries.")
        if missing_embeddings:
            recommendations.append(f"{missing_embeddings} documents are missing embeddings.")
        metadata_missing = sum(1 for doc in documents if self._metadata_ratio(doc) < 1.0)
        if metadata_missing:
            recommendations.append(f"{metadata_missing} documents have incomplete metadata.")
        failed_docs = sum(1 for doc in documents if doc.status == DocumentStatus.failed)
        if failed_docs:
            recommendations.append(f"{failed_docs} documents failed processing.")

        label = "Poor"
        if score >= 0.85:
            label = "Excellent"
        elif score >= 0.7:
            label = "Good"
        elif score >= 0.5:
            label = "Fair"

        return ProjectHealthRead(
            score=round(score * 100, 1),
            label=label,
            recommendations=recommendations,
            documents_indexed=indexed,
            ocr_success_rate=round((ocr_success / total) * 100, 1),
            embedding_success_rate=round(((total_docs - missing_embeddings) / total) * 100, 1),
            metadata_completeness_rate=round((sum(metadata_rates) / len(metadata_rates)) * 100, 1),
            average_confidence=avg_confidence,
            average_citation_coverage=avg_coverage,
            duplicate_documents=duplicates,
            missing_summaries=missing_summaries,
            missing_embeddings=missing_embeddings,
        )

    def _compute_document_trust_score(
        self, document: Document, confidence_values: list[float]
    ) -> float:
        score = 0.0
        if document.status == DocumentStatus.completed:
            score += 0.35
        if document.chunks:
            score += 0.2
        score += 0.2 * self._metadata_ratio(document)
        if confidence_values:
            score += 0.25 * (sum(confidence_values) / len(confidence_values))
        return round(min(score, 1.0) * 100, 1)

    def _document_ocr_quality(self, document: Document) -> str:
        metadata = document.metadata_ or {}
        quality = metadata.get("ocr_quality") or metadata.get("ocr_confidence")
        if isinstance(quality, (int, float)):
            return "Excellent" if float(quality) >= 0.85 else "Low Quality"
        return "Available" if metadata.get("extraction_method") else "Unknown"

    def _document_metadata_quality(self, document: Document) -> str:
        ratio = self._metadata_ratio(document)
        if ratio >= 1:
            return "Complete"
        if ratio >= 0.5:
            return "Partial"
        return "Missing"

    def _metadata_ratio(self, document: Document) -> float:
        metadata = document.metadata_ or {}
        keys = ["document_type", "extraction_method", "processing_time"]
        populated = sum(1 for key in keys if metadata.get(key))
        return populated / len(keys)

    def _get_traces(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> list[AIResponseTrace]:
        stmt = (
            select(AIResponseTrace)
            .options(selectinload(AIResponseTrace.retrieval_chunks))
            .where(AIResponseTrace.user_id == user.id)
            .order_by(AIResponseTrace.created_at.desc())
        )
        if project_id is not None:
            stmt = stmt.where(AIResponseTrace.project_id == project_id)
        return list(db.scalars(stmt).all())

    def _get_retrieval_chunks(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> list[AIRetrievalChunk]:
        stmt = (
            select(AIRetrievalChunk)
            .join(AIResponseTrace, AIRetrievalChunk.trace_id == AIResponseTrace.id)
            .where(AIResponseTrace.user_id == user.id)
        )
        if project_id is not None:
            stmt = stmt.where(AIResponseTrace.project_id == project_id)
        return list(db.scalars(stmt).all())

    def _get_documents(
        self, db: Session, user: User, project_id: UUID
    ) -> list[Document]:
        return list(
            db.scalars(
                select(Document)
                .options(
                    selectinload(Document.chunks),
                    selectinload(Document.knowledge),
                )
                .where(Document.user_id == user.id, Document.project_id == project_id)
                .order_by(Document.created_at.desc())
            ).all()
        )

    def _get_discovery_searches(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> list[DiscoverySearch]:
        stmt = select(DiscoverySearch).where(DiscoverySearch.user_id == user.id).order_by(
            DiscoverySearch.created_at.desc()
        )
        if project_id is not None:
            stmt = stmt.join(DiscoveryImport, DiscoveryImport.search_id == DiscoverySearch.id).where(
                DiscoveryImport.project_id == project_id
            )
        return list(db.scalars(stmt).all())

    def _get_activity_logs(
        self, db: Session, user: User, project_id: UUID | None = None, limit: int = 100
    ) -> list[ActivityLog]:
        stmt = select(ActivityLog).where(ActivityLog.user_id == user.id).order_by(
            ActivityLog.created_at.desc()
        )
        if project_id is not None:
            stmt = stmt.where(ActivityLog.project_id == project_id)
        return list(db.scalars(stmt.limit(limit)).all())

    def _count_reports(self, db: Session, user: User, project_id: UUID | None = None) -> int:
        stmt = select(func.count()).select_from(ResearchReport).where(ResearchReport.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(ResearchReport.project_id == project_id)
        return db.scalar(stmt) or 0

    def _count_discovery_imports(
        self, db: Session, user: User, project_id: UUID | None = None
    ) -> int:
        stmt = select(func.count()).select_from(DiscoveryImport).where(DiscoveryImport.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(DiscoveryImport.project_id == project_id)
        return db.scalar(stmt) or 0

    def _daily_count_points(self, traces: list[AIResponseTrace]) -> list[AnalyticsCountPoint]:
        grouped = Counter(trace.created_at.date().isoformat() for trace in traces)
        return [
            AnalyticsCountPoint(date=date, count=count)
            for date, count in sorted(grouped.items())
        ]

    def _daily_metric_points(
        self, traces: list[AIResponseTrace], reducer
    ) -> list[AnalyticsMetricPoint]:
        grouped: dict[str, list[AIResponseTrace]] = defaultdict(list)
        for trace in traces:
            grouped[trace.created_at.date().isoformat()].append(trace)
        return [
            AnalyticsMetricPoint(date=date, value=round(float(reducer(items)), 4))
            for date, items in sorted(grouped.items())
        ]

    def _top_category_values(
        self, values: dict[str, int] | Counter[str], limit: int = 10
    ) -> list[AnalyticsCategoryValue]:
        return [
            AnalyticsCategoryValue(label=label, value=float(value))
            for label, value in sorted(values.items(), key=lambda item: item[1], reverse=True)[:limit]
        ]

    def _document_title_map(
        self, db: Session, user: User, project_id: UUID | None
    ) -> dict[str, str]:
        stmt = select(Document.id, Document.title).where(Document.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(Document.project_id == project_id)
        return {str(doc_id): title for doc_id, title in db.execute(stmt).all()}

    def _avg(self, values: list[float]) -> float | None:
        if not values:
            return None
        return round(sum(values) / len(values), 4)

    def _f(self, value) -> float:
        return float(value or 0)


analytics_service = AnalyticsService()
