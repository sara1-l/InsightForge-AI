import logging
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import bad_request, not_found
from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.document_processing_log import DocumentProcessingLog, ProcessingEventType
from app.models.user import User
from app.retrieval.chunker import chunk_text
from app.retrieval.embeddings import embedding_service
from app.services.project_service import project_service

logger = logging.getLogger(__name__)


class IndexingService:
    def index_document(self, db: Session, document_id: UUID) -> int:
        document = db.get(Document, document_id)
        if document is None:
            logger.warning("Document %s not found for indexing", document_id)
            return 0

        if document.status != DocumentStatus.completed:
            logger.info("Skipping indexing for document %s with status %s", document_id, document.status)
            return 0

        extracted_text = (document.extracted_text or "").strip()
        if not extracted_text:
            self._log(
                db,
                document,
                ProcessingEventType.indexing_failed,
                "No extracted text available for indexing",
            )
            db.commit()
            return 0

        try:
            self._log(
                db,
                document,
                ProcessingEventType.chunking_started,
                "Starting document chunking",
            )
            db.commit()

            chunks = chunk_text(
                extracted_text,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
            )
            if not chunks:
                raise ValueError("Chunking produced no chunks")

            self._log(
                db,
                document,
                ProcessingEventType.chunking_completed,
                "Document chunking completed",
                {"chunk_count": len(chunks)},
            )
            self._log(
                db,
                document,
                ProcessingEventType.embedding_started,
                "Generating chunk embeddings",
                {"chunk_count": len(chunks)},
            )
            db.commit()

            embeddings = embedding_service.encode_texts([chunk.text for chunk in chunks])
            if len(embeddings) != len(chunks):
                raise ValueError("Embedding count does not match chunk count")

            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))

            for chunk, vector in zip(chunks, embeddings, strict=True):
                db.add(
                    DocumentChunk(
                        document_id=document_id,
                        chunk_index=chunk.index,
                        chunk_text=chunk.text,
                        chunk_metadata=chunk.metadata,
                        embedding=vector,
                    )
                )

            self._log(
                db,
                document,
                ProcessingEventType.embedding_completed,
                "Chunk embeddings generated",
                {"chunk_count": len(chunks), "model": settings.embedding_model},
            )
            self._log(
                db,
                document,
                ProcessingEventType.indexing_completed,
                "Document indexed for semantic retrieval",
                {"chunk_count": len(chunks)},
            )
            db.commit()
            return len(chunks)
        except Exception as exc:
            db.rollback()
            document = db.get(Document, document_id)
            if document is not None:
                self._log(
                    db,
                    document,
                    ProcessingEventType.indexing_failed,
                    "Document indexing failed",
                    {"error": str(exc)},
                )
                db.commit()
            logger.exception("Indexing failed for document %s", document_id)
            return 0

    def reindex_document(self, db: Session, user: User, project_id: UUID, document_id: UUID) -> int:
        project_service.get_project(db, user, project_id)
        document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.project_id == project_id,
                Document.user_id == user.id,
            )
        )
        if document is None:
            raise not_found("Document")
        if document.status != DocumentStatus.completed:
            raise bad_request("Document must be fully processed before reindexing")
        if not (document.extracted_text or "").strip():
            raise bad_request("Document has no extracted text to index")
        return self.index_document(db, document_id)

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


indexing_service = IndexingService()
