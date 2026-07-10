import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.analysis.knowledge_base import project_knowledge_base
from app.analysis.llm_schemas import (
    GapAnalysisLLMSchema,
    RecommendationsLLMSchema,
    SynthesisLLMSchema,
)
from app.analysis.prompts import (
    GAP_ANALYSIS_SYSTEM_PROMPT,
    RECOMMENDATIONS_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    build_evidence_context,
    build_gap_analysis_user_prompt,
    build_recommendations_user_prompt,
    build_synthesis_user_prompt,
)
from app.analysis.trends import comparison_service, trend_analysis_service
from app.core.config import settings
from app.core.exceptions import bad_request
from app.intelligence.executive_docx import build_executive_insights_docx
from app.intelligence.executive_pdf import build_executive_insights_pdf
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.user import User
from app.schemas.project_intelligence import (
    ComparisonResult,
    EvidenceCitation,
    GapAnalysisResult,
    ProjectIntelligenceSnapshot,
    ProjectSynthesis,
    Recommendation,
    RecommendationsResult,
    ResearchGap,
)
from app.services.retrieval_service import retrieval_service

logger = logging.getLogger(__name__)


class ProjectIntelligenceEngine:
    EVIDENCE_QUERIES = [
        "key findings results methodology limitations future work",
        "algorithms technologies datasets research gaps",
        "objectives conclusions consensus disagreements",
    ]

    def compare_documents(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_ids: list[UUID],
    ) -> ComparisonResult:
        items = project_knowledge_base.load_project_knowledge(
            db, user, project_id, document_ids
        )
        if len(items) < 2:
            raise bad_request("Select at least two documents to compare")

        chunks = retrieval_service.semantic_search_diverse(
            db,
            user,
            "methodology results objectives limitations algorithms dataset",
            project_id=project_id,
            document_ids=document_ids,
            per_document_k=2,
        )
        return comparison_service.compare(items, chunks)

    def compute_trends(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ):
        items = project_knowledge_base.require_knowledge(db, user, project_id)
        return trend_analysis_service.analyze(items)

    def synthesize(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        items=None,
        chunks=None,
    ) -> ProjectSynthesis:
        if items is None:
            items = project_knowledge_base.require_knowledge(db, user, project_id)
        if chunks is None:
            chunks = self._retrieve_evidence(db, user, project_id)

        knowledge_context = project_knowledge_base.format_knowledge_context(items)
        evidence_context = build_evidence_context(chunks)

        try:
            llm_result = llm_service.generate_structured_response(
                SYNTHESIS_SYSTEM_PROMPT,
                build_synthesis_user_prompt(knowledge_context, evidence_context),
                SynthesisLLMSchema,
            )
        except LLMProviderError as exc:
            raise bad_request(exc.user_message) from exc

        low_confidence = llm_result.confidence == "low" or not chunks
        citations = self._chunks_to_citations(chunks)

        return ProjectSynthesis(
            executive_summary=llm_result.executive_summary,
            key_findings=llm_result.key_findings,
            consensus=llm_result.consensus,
            disagreements=llm_result.disagreements,
            important_numbers=llm_result.important_numbers,
            overall_conclusion=llm_result.overall_conclusion,
            documents_analyzed=[item.document_title for item in items],
            citations=citations,
            confidence=llm_result.confidence,
            low_confidence=low_confidence,
        )

    def analyze_gaps(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        items=None,
        chunks=None,
    ) -> GapAnalysisResult:
        if items is None:
            items = project_knowledge_base.require_knowledge(db, user, project_id)
        if chunks is None:
            chunks = self._retrieve_evidence(db, user, project_id)

        knowledge_context = project_knowledge_base.format_knowledge_context(items)
        evidence_context = build_evidence_context(chunks)

        try:
            llm_result = llm_service.generate_structured_response(
                GAP_ANALYSIS_SYSTEM_PROMPT,
                build_gap_analysis_user_prompt(knowledge_context, evidence_context),
                GapAnalysisLLMSchema,
            )
        except LLMProviderError as exc:
            raise bad_request(exc.user_message) from exc

        doc_title_map = {item.document_title.lower(): item for item in items}
        citations = self._chunks_to_citations(chunks)

        return GapAnalysisResult(
            missing_topics=self._map_gaps(llm_result.missing_topics, doc_title_map, citations),
            weakly_studied_areas=self._map_gaps(
                llm_result.weakly_studied_areas, doc_title_map, citations
            ),
            contradictory_findings=self._map_gaps(
                llm_result.contradictory_findings, doc_title_map, citations
            ),
            future_opportunities=self._map_gaps(
                llm_result.future_opportunities, doc_title_map, citations
            ),
            low_confidence=llm_result.confidence == "low" or not chunks,
        )

    def generate_recommendations(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        gaps: GapAnalysisResult | None = None,
        items=None,
        chunks=None,
    ) -> RecommendationsResult:
        if items is None:
            items = project_knowledge_base.require_knowledge(db, user, project_id)
        if chunks is None:
            chunks = self._retrieve_evidence(db, user, project_id)
        if gaps is None:
            gaps = self.analyze_gaps(db, user, project_id, items=items, chunks=chunks)

        gap_summary = self._summarize_gaps(gaps)
        knowledge_context = project_knowledge_base.format_knowledge_context(items)
        evidence_context = build_evidence_context(chunks)

        try:
            llm_result = llm_service.generate_structured_response(
                RECOMMENDATIONS_SYSTEM_PROMPT,
                build_recommendations_user_prompt(
                    knowledge_context, gap_summary, evidence_context
                ),
                RecommendationsLLMSchema,
            )
        except LLMProviderError as exc:
            raise bad_request(exc.user_message) from exc

        doc_title_map = {item.document_title.lower(): item for item in items}
        citations = self._chunks_to_citations(chunks)

        return RecommendationsResult(
            future_research_directions=self._map_recommendations(
                llm_result.future_research_directions, doc_title_map, citations
            ),
            suggested_experiments=self._map_recommendations(
                llm_result.suggested_experiments, doc_title_map, citations
            ),
            related_topics=self._map_recommendations(
                llm_result.related_topics, doc_title_map, citations
            ),
            recommended_papers=self._map_recommendations(
                llm_result.recommended_papers, doc_title_map, citations
            ),
            learning_roadmap=self._map_recommendations(
                llm_result.learning_roadmap, doc_title_map, citations
            ),
            low_confidence=llm_result.confidence == "low" or not chunks,
        )

    def build_snapshot(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ) -> ProjectIntelligenceSnapshot:
        items = project_knowledge_base.require_knowledge(db, user, project_id)
        chunks = self._retrieve_evidence(db, user, project_id)

        trends = trend_analysis_service.analyze(items)
        synthesis = self.synthesize(db, user, project_id, items=items, chunks=chunks)
        gaps = self.analyze_gaps(db, user, project_id, items=items, chunks=chunks)
        recommendations = self.generate_recommendations(
            db, user, project_id, gaps=gaps, items=items, chunks=chunks
        )

        return ProjectIntelligenceSnapshot(
            synthesis=synthesis,
            trends=trends,
            gaps=gaps,
            recommendations=recommendations,
            top_technologies=trend_analysis_service.top_technologies(trends),
            top_algorithms=trend_analysis_service.top_algorithms(trends),
            top_concepts=trend_analysis_service.top_concepts(items),
            document_count=len(items),
            analyzed_document_ids=[item.document_id for item in items],
        )

    def export_report(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        fmt: str,
        snapshot: ProjectIntelligenceSnapshot | None = None,
        project_name: str = "Research Project",
    ) -> tuple[bytes, str, str]:
        if snapshot is None:
            snapshot = self.build_snapshot(db, user, project_id)

        if fmt == "docx":
            return self._export_docx(snapshot, project_name)
        if fmt == "pdf":
            return self._export_pdf(snapshot, project_name)
        raise bad_request("Format must be pdf or docx")

    def _retrieve_evidence(
        self, db: Session, user: User, project_id: UUID
    ) -> list[dict]:
        chunks: list[dict] = []
        seen: set[tuple[str, int]] = set()
        for query in self.EVIDENCE_QUERIES:
            results = retrieval_service.semantic_search_diverse(
                db,
                user,
                query,
                project_id=project_id,
                per_document_k=2,
            )
            for chunk in results:
                key = (str(chunk["document_id"]), chunk["chunk_index"])
                if key not in seen:
                    seen.add(key)
                    chunks.append(chunk)
        chunks.sort(key=lambda item: item["similarity_score"], reverse=True)
        return chunks[: settings.project_intelligence_max_chunks]

    def _map_gaps(
        self,
        items,
        doc_title_map: dict,
        fallback_citations: list[EvidenceCitation],
    ) -> list[ResearchGap]:
        gaps: list[ResearchGap] = []
        for item in items:
            evidence = self._evidence_for_docs(item.supporting_documents, doc_title_map)
            if not evidence and item.evidence_excerpt:
                evidence = fallback_citations[:2]
            gaps.append(
                ResearchGap(
                    topic=item.topic,
                    description=item.description,
                    gap_type=item.gap_type,
                    evidence=evidence,
                    confidence="medium",
                )
            )
        return gaps

    def _map_recommendations(
        self,
        items,
        doc_title_map: dict,
        fallback_citations: list[EvidenceCitation],
    ) -> list[Recommendation]:
        recs: list[Recommendation] = []
        for item in items:
            evidence = self._evidence_for_docs(item.supporting_documents, doc_title_map)
            if not evidence:
                evidence = fallback_citations[:2]
            recs.append(
                Recommendation(
                    title=item.title,
                    description=item.description,
                    category=item.category,
                    rationale=item.rationale,
                    evidence=evidence,
                    confidence=item.confidence,
                )
            )
        return recs

    def _evidence_for_docs(
        self,
        doc_titles: list[str],
        doc_title_map: dict,
    ) -> list[EvidenceCitation]:
        evidence: list[EvidenceCitation] = []
        for title in doc_titles:
            match = doc_title_map.get(title.lower())
            if match:
                evidence.append(
                    EvidenceCitation(
                        document_id=match.document_id,
                        document_title=match.document_title,
                        excerpt=f"Structured knowledge from {match.document_title}",
                        similarity_score=None,
                    )
                )
        return evidence

    def _chunks_to_citations(self, chunks: list[dict]) -> list[EvidenceCitation]:
        citations: list[EvidenceCitation] = []
        seen: set[tuple[str, int]] = set()
        for chunk in chunks[:10]:
            key = (str(chunk["document_id"]), chunk["chunk_index"])
            if key in seen:
                continue
            seen.add(key)
            citations.append(
                EvidenceCitation(
                    document_id=chunk["document_id"],
                    document_title=chunk["document_title"],
                    chunk_index=chunk["chunk_index"],
                    excerpt=chunk["chunk_text"][:280],
                    similarity_score=chunk["similarity_score"],
                )
            )
        return citations

    def _summarize_gaps(self, gaps: GapAnalysisResult) -> str:
        parts: list[str] = []
        for label, items in [
            ("Missing Topics", gaps.missing_topics),
            ("Weak Areas", gaps.weakly_studied_areas),
            ("Contradictions", gaps.contradictory_findings),
            ("Opportunities", gaps.future_opportunities),
        ]:
            if items:
                parts.append(f"{label}:")
                for gap in items:
                    parts.append(f"- {gap.topic}: {gap.description}")
        return "\n".join(parts) or "No significant gaps identified."

    def _export_docx(
        self, snapshot: ProjectIntelligenceSnapshot, project_name: str
    ) -> tuple[bytes, str, str]:
        content = build_executive_insights_docx(
            snapshot,
            project_name=project_name,
            generated_at=datetime.now(timezone.utc),
        )
        filename = f"{project_name.replace(' ', '_')}_executive_insights.docx"
        return (
            content,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename,
        )

    def _export_pdf(
        self, snapshot: ProjectIntelligenceSnapshot, project_name: str
    ) -> tuple[bytes, str, str]:
        content = build_executive_insights_pdf(
            snapshot,
            project_name=project_name,
            generated_at=datetime.now(timezone.utc),
        )
        filename = f"{project_name.replace(' ', '_')}_executive_insights.pdf"
        return content, "application/pdf", filename


project_intelligence_engine = ProjectIntelligenceEngine()
