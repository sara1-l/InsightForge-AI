import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analysis.knowledge_base import project_knowledge_base
from app.analysis.prompts import build_evidence_context
from app.analysis.trends import comparison_service
from app.core.config import settings
from app.core.exceptions import bad_request, not_found
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.research_report import ResearchReport, ResearchReportVersion
from app.models.user import User
from app.models.workspace import ActivityType
from app.reports.citations import (
    build_reference_list,
    document_title_map,
    replace_doc_markers_with_keys,
)
from app.reports.export import export_report
from app.reports.llm_schemas import GeneratedReportLLM, ReportSectionLLM
from app.reports.prompts import build_report_system_prompt, build_report_user_prompt
from app.reports.quality import (
    build_quality_report,
    dedupe_section_content,
    normalize_sections,
    validate_cited_documents,
)
from app.reports.types import ReportStatus, ReportType, sections_for_report_type
from app.schemas.research_report import (
    GenerateReportRequest,
    RegenerateReportRequest,
    ReportContentRead,
    ReportReferenceRead,
    ReportSectionRead,
    ReportVersionRead,
    ResearchReportListItem,
    ResearchReportListResponse,
    ResearchReportRead,
    UpdateReportContentRequest,
)
from app.services.project_intelligence_service import project_intelligence_engine
from app.services.project_service import project_service
from app.services.retrieval_service import retrieval_service
from app.services.workspace_service import workspace_service

logger = logging.getLogger(__name__)


class ReportService:
    EVIDENCE_QUERIES = [
        "introduction background related work methodology",
        "dataset algorithms technologies results accuracy",
        "limitations future work research gaps contradictions",
    ]

    def generate_report(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        payload: GenerateReportRequest,
    ) -> ResearchReportRead:
        project = project_service.get_project(db, user, project_id)
        doc_ids = payload.document_ids

        items = project_knowledge_base.load_project_knowledge(db, user, project_id, doc_ids)
        with_knowledge = [item for item in items if item.knowledge is not None]
        if not with_knowledge:
            raise bad_request(
                "No extracted knowledge available. Wait for document processing or select other documents."
            )

        title = payload.title or self._default_title(payload.report_type, project.name)
        report = ResearchReport(
            user_id=user.id,
            project_id=project_id,
            report_type=payload.report_type,
            citation_style=payload.citation_style,
            writing_style=payload.writing_style,
            title=title,
            document_ids=[str(doc_id) for doc_id in (doc_ids or [item.document_id for item in items])],
            status=ReportStatus.generating,
        )
        db.add(report)
        db.commit()
        db.refresh(report)

        try:
            content, quality = self._build_report_content(
                db,
                user,
                project_id,
                project.name,
                payload.report_type,
                payload.citation_style,
                payload.writing_style,
                with_knowledge,
                payload.custom_instructions,
            )
            version = self._save_version(db, report, content, quality)
            report.status = ReportStatus.completed
            report.current_version_number = version.version_number
            report.error_message = None
            db.commit()
            db.refresh(report)

            workspace_service.log_activity(
                db,
                user,
                ActivityType.report_generated,
                f"Generated report: {report.title}",
                project_id=project_id,
                metadata={"report_id": str(report.id), "report_type": payload.report_type.value},
            )
            return self._to_read(db, report)
        except Exception as exc:
            logger.exception("Report generation failed")
            report.status = ReportStatus.failed
            report.error_message = str(exc)[:500]
            db.commit()
            raise bad_request(f"Report generation failed: {exc}") from exc

    def regenerate_report(
        self,
        db: Session,
        user: User,
        report_id: UUID,
        payload: RegenerateReportRequest,
    ) -> ResearchReportRead:
        report = self._get_report(db, user, report_id)
        if payload.citation_style:
            report.citation_style = payload.citation_style
        if payload.writing_style:
            report.writing_style = payload.writing_style

        project = project_service.get_project(db, user, report.project_id)
        doc_ids = [UUID(doc_id) for doc_id in (report.document_ids or [])] or None
        items = project_knowledge_base.load_project_knowledge(db, user, report.project_id, doc_ids)
        with_knowledge = [item for item in items if item.knowledge is not None]
        if not with_knowledge:
            raise bad_request("No extracted knowledge available for regeneration.")

        report.status = ReportStatus.generating
        db.commit()

        try:
            content, quality = self._build_report_content(
                db,
                user,
                report.project_id,
                project.name,
                report.report_type,
                report.citation_style,
                report.writing_style,
                with_knowledge,
                payload.custom_instructions,
            )
            version = self._save_version(db, report, content, quality)
            report.status = ReportStatus.completed
            report.current_version_number = version.version_number
            report.error_message = None
            db.commit()
            db.refresh(report)
            return self._to_read(db, report)
        except Exception as exc:
            report.status = ReportStatus.failed
            report.error_message = str(exc)[:500]
            db.commit()
            raise bad_request(f"Report regeneration failed: {exc}") from exc

    def update_report_content(
        self,
        db: Session,
        user: User,
        report_id: UUID,
        payload: UpdateReportContentRequest,
    ) -> ResearchReportRead:
        report = self._get_report(db, user, report_id)
        version = self._latest_version(db, report.id)
        if version is None:
            raise bad_request("Report has no generated content yet.")

        base = ReportContentRead.model_validate(version.content)
        edited = (
            ReportContentRead.model_validate(version.edited_content)
            if version.edited_content
            else ReportContentRead(
                title=base.title,
                abstract=base.abstract,
                sections=[],
                references=base.references,
                metadata=base.metadata,
            )
        )

        if payload.title is not None:
            edited.title = payload.title
            report.title = payload.title
        if payload.abstract is not None:
            edited.abstract = payload.abstract
        if payload.sections is not None:
            edited.sections = payload.sections

        version.edited_content = edited.model_dump()
        db.commit()

        workspace_service.log_activity(
            db,
            user,
            ActivityType.report_updated,
            f"Updated report: {report.title}",
            project_id=report.project_id,
            metadata={"report_id": str(report.id)},
        )
        db.refresh(report)
        return self._to_read(db, report)

    def list_reports(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ) -> ResearchReportListResponse:
        project_service.get_project(db, user, project_id)
        stmt = (
            select(ResearchReport)
            .where(ResearchReport.project_id == project_id, ResearchReport.user_id == user.id)
            .order_by(ResearchReport.updated_at.desc())
        )
        items = db.scalars(stmt).all()
        return ResearchReportListResponse(
            items=[
                ResearchReportListItem(
                    id=item.id,
                    project_id=item.project_id,
                    report_type=item.report_type,
                    title=item.title,
                    status=item.status,
                    current_version_number=item.current_version_number,
                    created_at=item.created_at,
                    updated_at=item.updated_at,
                )
                for item in items
            ],
            total=len(items),
        )

    def get_report(self, db: Session, user: User, report_id: UUID) -> ResearchReportRead:
        report = self._get_report(db, user, report_id)
        return self._to_read(db, report)

    def list_versions(
        self,
        db: Session,
        user: User,
        report_id: UUID,
    ) -> list[ReportVersionRead]:
        report = self._get_report(db, user, report_id)
        versions = db.scalars(
            select(ResearchReportVersion)
            .where(ResearchReportVersion.report_id == report.id)
            .order_by(ResearchReportVersion.version_number.desc())
        ).all()
        return [self._version_to_read(version) for version in versions]

    def export(
        self,
        db: Session,
        user: User,
        report_id: UUID,
        fmt: str,
    ) -> tuple[bytes | str, str, str]:
        report = self._get_report(db, user, report_id)
        version = self._latest_version(db, report.id)
        if version is None:
            raise bad_request("Report has no content to export.")

        content = ReportContentRead.model_validate(version.content)
        edited = (
            ReportContentRead.model_validate(version.edited_content)
            if version.edited_content
            else None
        )
        base_name = report.title.replace(" ", "_")[:80]
        export_context = {
            "report_type": getattr(report.report_type, "value", str(report.report_type)),
            "citation_style": getattr(report.citation_style, "value", str(report.citation_style)),
            "writing_style": getattr(report.writing_style, "value", str(report.writing_style)),
            "quality_report": version.quality_report,
            "generated_at": version.created_at,
        }
        return export_report(fmt, content, edited, base_name, context=export_context)

    def _build_report_content(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        project_name: str,
        report_type: ReportType,
        citation_style,
        writing_style,
        items,
        custom_instructions: str | None,
    ) -> tuple[dict, dict]:
        chunks = self._retrieve_evidence(db, user, project_id, items)
        knowledge_context = project_knowledge_base.format_knowledge_context(items)
        evidence_context = build_evidence_context(chunks)

        supplemental = self._supplemental_context(db, user, project_id, report_type, items, chunks)
        if supplemental:
            evidence_context = f"{evidence_context}\n\nSUPPLEMENTAL STRUCTURED DATA:\n{supplemental}"

        document_titles = [item.document_title for item in items]
        system_prompt = build_report_system_prompt(report_type, writing_style)
        user_prompt = build_report_user_prompt(
            project_name,
            knowledge_context,
            evidence_context,
            document_titles,
            custom_instructions,
        )

        try:
            llm_result = llm_service.generate_structured_response(
                system_prompt,
                user_prompt,
                GeneratedReportLLM,
            )
        except LLMProviderError as exc:
            raise bad_request(exc.user_message) from exc

        sections = normalize_sections(llm_result, report_type)
        valid_titles = {item.document_title for item in items}
        sections, warnings = validate_cited_documents(sections, valid_titles)
        sections = dedupe_section_content(sections)

        title_map = document_title_map(items)
        doc_meta = []
        for item in items:
            refs = item.knowledge.references if item.knowledge else None
            doc_meta.append(
                {
                    "document_id": item.document_id,
                    "document_title": item.document_title,
                    "original_filename": item.original_filename,
                    "knowledge_references": refs,
                }
            )
        references = build_reference_list(doc_meta, citation_style)
        key_by_title = {doc["document_title"]: ref["key"] for doc, ref in zip(doc_meta, references, strict=True)}

        final_sections: list[ReportSectionRead] = []
        for section in sections:
            content = replace_doc_markers_with_keys(section.content, key_by_title)
            final_sections.append(
                ReportSectionRead(
                    section_id=section.section_id,
                    title=section.title,
                    content=content,
                    cited_documents=section.cited_documents,
                    disagreement_note=section.disagreement_note,
                )
            )

        content = ReportContentRead(
            title=llm_result.title or self._default_title(report_type, project_name),
            abstract=llm_result.abstract,
            sections=final_sections,
            references=[ReportReferenceRead.model_validate(ref) for ref in references],
            metadata={
                "confidence": llm_result.confidence,
                "documents_analyzed": document_titles,
                "synthesis_notes": llm_result.synthesis_notes,
                "section_ids": sections_for_report_type(report_type),
            },
        ).model_dump()

        quality = build_quality_report(
            warnings,
            llm_result.confidence,
            len(chunks),
            len(items),
        )
        return content, quality

    def _supplemental_context(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        report_type: ReportType,
        items,
        chunks: list[dict],
    ) -> str:
        if report_type == ReportType.comparison and len(items) >= 2:
            comparison = comparison_service.compare(items, chunks)
            lines = ["COMPARISON TABLE DATA:"]
            for row in comparison.rows:
                values = " | ".join(f"{title}: {val or 'N/A'}" for title, val in row.values.items())
                lines.append(f"- {row.field}: {values}")
            if comparison.differences:
                lines.append("DIFFERENCES:")
                lines.extend(f"- {diff}" for diff in comparison.differences)
            return "\n".join(lines)

        if report_type == ReportType.research_gap:
            gaps = project_intelligence_engine.analyze_gaps(
                db, user, project_id, items=items, chunks=chunks
            )
            parts = ["GAP ANALYSIS:"]
            for label, gap_list in [
                ("Missing Topics", gaps.missing_topics),
                ("Contradictions", gaps.contradictory_findings),
                ("Weak Areas", gaps.weakly_studied_areas),
                ("Opportunities", gaps.future_opportunities),
            ]:
                if gap_list:
                    parts.append(f"{label}:")
                    for gap in gap_list:
                        parts.append(f"- {gap.topic}: {gap.description}")
            return "\n".join(parts)

        return ""

    def _retrieve_evidence(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        items,
    ) -> list[dict]:
        document_ids = [item.document_id for item in items]
        chunks: list[dict] = []
        seen: set[tuple[str, int]] = set()
        for query in self.EVIDENCE_QUERIES:
            results = retrieval_service.semantic_search_diverse(
                db,
                user,
                query,
                project_id=project_id,
                document_ids=document_ids,
                per_document_k=2,
            )
            for chunk in results:
                key = (str(chunk["document_id"]), chunk["chunk_index"])
                if key not in seen:
                    seen.add(key)
                    chunks.append(chunk)
        chunks.sort(key=lambda item: item["similarity_score"], reverse=True)
        return chunks[: settings.project_intelligence_max_chunks]

    def _save_version(
        self,
        db: Session,
        report: ResearchReport,
        content: dict,
        quality: dict,
    ) -> ResearchReportVersion:
        next_version = report.current_version_number + 1
        version = ResearchReportVersion(
            report_id=report.id,
            version_number=next_version,
            content=content,
            quality_report=quality,
            edited_content=None,
        )
        db.add(version)
        db.flush()
        return version

    def _get_report(self, db: Session, user: User, report_id: UUID) -> ResearchReport:
        report = db.get(ResearchReport, report_id)
        if report is None or report.user_id != user.id:
            raise not_found("Report")
        return report

    def _latest_version(self, db: Session, report_id: UUID) -> ResearchReportVersion | None:
        return db.scalar(
            select(ResearchReportVersion)
            .where(ResearchReportVersion.report_id == report_id)
            .order_by(ResearchReportVersion.version_number.desc())
            .limit(1)
        )

    def _to_read(self, db: Session, report: ResearchReport) -> ResearchReportRead:
        version = self._latest_version(db, report.id)
        return ResearchReportRead(
            id=report.id,
            project_id=report.project_id,
            report_type=report.report_type,
            citation_style=report.citation_style,
            writing_style=report.writing_style,
            title=report.title,
            document_ids=[UUID(doc_id) for doc_id in report.document_ids] if report.document_ids else None,
            status=report.status,
            error_message=report.error_message,
            current_version_number=report.current_version_number,
            current_version=self._version_to_read(version) if version else None,
            created_at=report.created_at,
            updated_at=report.updated_at,
        )

    def _version_to_read(self, version: ResearchReportVersion) -> ReportVersionRead:
        edited = (
            ReportContentRead.model_validate(version.edited_content)
            if version.edited_content
            else None
        )
        return ReportVersionRead(
            id=version.id,
            version_number=version.version_number,
            content=ReportContentRead.model_validate(version.content),
            edited_content=edited,
            quality_report=version.quality_report,
            generation_notes=version.generation_notes,
            created_at=version.created_at,
        )

    def _default_title(self, report_type: ReportType, project_name: str) -> str:
        label = report_type.value.replace("_", " ").title()
        return f"{label} — {project_name}"


report_service = ReportService()
