import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chat.confidence import compute_confidence, should_refuse_answer
from app.chat.prompts import build_user_prompt
from app.core.config import settings
from app.core.exceptions import bad_request, not_found
from app.knowledge.prompts import (
    ACTION_RETRIEVAL_QUERIES,
    EXTRACTION_SYSTEM_PROMPT,
    build_action_system_prompt,
    build_extraction_user_prompt,
)
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.document import Document, DocumentStatus
from app.models.document_knowledge import DocumentKnowledge, KnowledgeStatus
from app.models.document_processing_log import DocumentProcessingLog, ProcessingEventType
from app.models.user import User
from app.schemas.knowledge import (
    DocumentKnowledgeRead,
    ExtractedKnowledgeSchema,
    InsightAction,
    KnowledgeStatus as KnowledgeStatusSchema,
)
from app.services.project_service import project_service
from app.services.retrieval_service import retrieval_service

logger = logging.getLogger(__name__)


class KnowledgeExtractionService:
    def extract_document(self, db: Session, document_id: UUID) -> None:
        document = db.get(Document, document_id)
        if document is None or document.status != DocumentStatus.completed:
            return

        text = (document.extracted_text or "").strip()
        if not text:
            return

        record = db.scalar(
            select(DocumentKnowledge).where(DocumentKnowledge.document_id == document_id)
        )
        if record is None:
            record = DocumentKnowledge(document_id=document_id, status=KnowledgeStatus.pending)
            db.add(record)

        record.status = KnowledgeStatus.processing
        record.error_message = None
        self._log(
            db,
            document,
            ProcessingEventType.knowledge_extraction_started,
            "Starting AI knowledge extraction",
        )
        db.commit()

        try:
            truncated = text[: settings.knowledge_extraction_max_chars]
            user_prompt = build_extraction_user_prompt(
                document.title, document.original_filename, truncated
            )
            extracted = llm_service.generate_structured_response(
                EXTRACTION_SYSTEM_PROMPT,
                user_prompt,
                ExtractedKnowledgeSchema,
            )
            confidence, low_confidence = self._estimate_extraction_confidence(text, extracted)

            record.knowledge_data = extracted.model_dump(mode="json")
            record.status = KnowledgeStatus.completed
            record.confidence = confidence
            record.low_confidence = low_confidence
            record.error_message = None

            self._log(
                db,
                document,
                ProcessingEventType.knowledge_extraction_completed,
                "AI knowledge extraction completed",
                {
                    "document_type": extracted.document_type.value,
                    "confidence": confidence,
                },
            )
            db.commit()
        except LLMProviderError as exc:
            db.rollback()
            self._mark_failed(db, document_id, str(exc.user_message))
            logger.warning("Knowledge extraction failed for %s: %s", document_id, exc.user_message)
        except Exception as exc:
            db.rollback()
            self._mark_failed(db, document_id, str(exc))
            logger.exception("Knowledge extraction failed for document %s", document_id)

    def get_knowledge(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID,
    ) -> DocumentKnowledge:
        project_service.get_project(db, user, project_id)
        document = self._get_document(db, user, project_id, document_id)
        record = db.scalar(
            select(DocumentKnowledge).where(DocumentKnowledge.document_id == document.id)
        )
        if record is None:
            raise not_found("Document knowledge")
        return record

    def regenerate(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID,
    ) -> DocumentKnowledge:
        project_service.get_project(db, user, project_id)
        document = self._get_document(db, user, project_id, document_id)
        if document.status != DocumentStatus.completed:
            raise bad_request("Document must be fully processed before knowledge extraction")
        self.extract_document(db, document.id)
        record = db.scalar(
            select(DocumentKnowledge).where(DocumentKnowledge.document_id == document.id)
        )
        if record is None:
            raise not_found("Document knowledge")
        return record

    def to_read_model(self, record: DocumentKnowledge) -> DocumentKnowledgeRead:
        knowledge = None
        if record.knowledge_data:
            knowledge = ExtractedKnowledgeSchema.model_validate(record.knowledge_data)
        return DocumentKnowledgeRead(
            document_id=record.document_id,
            status=KnowledgeStatusSchema(record.status.value),
            confidence=record.confidence,
            low_confidence=record.low_confidence,
            knowledge=knowledge,
            error_message=record.error_message,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def run_insight_action(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID,
        action: InsightAction,
    ) -> dict:
        project_service.get_project(db, user, project_id)
        document = self._get_document(db, user, project_id, document_id)
        if document.status != DocumentStatus.completed:
            raise bad_request("Document must be fully processed")

        query = ACTION_RETRIEVAL_QUERIES.get(action.value, action.value)
        chunks = retrieval_service.semantic_search(
            db,
            user,
            query,
            project_id=project_id,
            document_id=document_id,
            top_k=settings.chat_retrieval_top_k,
        )
        confidence_str, low_confidence = compute_confidence(chunks)

        if not chunks or should_refuse_answer(chunks):
            return {
                "action": action.value,
                "content": "I cannot verify this answer from the uploaded document. Retrieval confidence is too low.",
                "confidence": "low",
                "low_confidence": True,
                "citations": [],
            }

        system_prompt = build_action_system_prompt(action.value)
        user_prompt = build_user_prompt(action.value.replace("_", " "), chunks)
        try:
            content = llm_service.generate_response(system_prompt, user_prompt)
        except LLMProviderError as exc:
            raise bad_request(exc.user_message) from exc

        if low_confidence or "cannot verify" in content.lower():
            low_confidence = True
            confidence_str = "low"

        citations = [
            {
                "chunk_index": item["chunk_index"],
                "similarity_score": item["similarity_score"],
                "excerpt": item["chunk_text"][:280],
            }
            for item in chunks[:5]
        ]
        return {
            "action": action.value,
            "content": content,
            "confidence": confidence_str,
            "low_confidence": low_confidence,
            "citations": citations,
        }

    def _estimate_extraction_confidence(
        self, text: str, extracted: ExtractedKnowledgeSchema
    ) -> tuple[str, bool]:
        populated = sum(
            1
            for value in [
                extracted.main_topic,
                extracted.problem_statement,
                extracted.methodology,
                extracted.results,
                extracted.key_findings,
            ]
            if value
        )
        text_len = len(text)
        if populated >= 3 and text_len > 500:
            return "high", False
        if populated >= 1 and text_len > 150:
            return "medium", populated < 2
        return "low", True

    def _mark_failed(self, db: Session, document_id: UUID, error: str) -> None:
        document = db.get(Document, document_id)
        record = db.scalar(
            select(DocumentKnowledge).where(DocumentKnowledge.document_id == document_id)
        )
        if record is not None:
            record.status = KnowledgeStatus.failed
            record.error_message = error
        if document is not None:
            self._log(
                db,
                document,
                ProcessingEventType.knowledge_extraction_failed,
                "AI knowledge extraction failed",
                {"error": error},
            )
        db.commit()

    def _get_document(
        self, db: Session, user: User, project_id: UUID, document_id: UUID
    ) -> Document:
        document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.project_id == project_id,
                Document.user_id == user.id,
            )
        )
        if document is None:
            raise not_found("Document")
        return document

    def _log(
        self,
        db: Session,
        document: Document,
        event_type: ProcessingEventType,
        message: str,
        details: dict | None = None,
    ) -> None:
        db.add(
            DocumentProcessingLog(
                document_id=document.id,
                event_type=event_type,
                message=message,
                details=details or {},
            )
        )


knowledge_extraction_service = KnowledgeExtractionService()
