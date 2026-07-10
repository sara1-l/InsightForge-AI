import re
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import BackgroundTasks, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import bad_request, forbidden, not_found
from app.models.document import Document, DocumentStatus
from app.models.document_processing_log import DocumentProcessingLog, ProcessingEventType
from app.schemas.document import DocumentTrustBadgeRead
from app.models.user import User
from app.models.workspace import ActivityType
from app.processing.pipeline import run_document_processing
from app.services.project_service import project_service
from app.services.workspace_service import workspace_service
from app.storage.local import storage

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class DocumentService:
    def _sanitize_filename(self, filename: str) -> str:
        base = Path(filename).name.strip() or "upload"
        cleaned = SAFE_FILENAME_RE.sub("_", base)
        return cleaned[:180] or "upload"

    def list_documents(
        self, db: Session, user: User, project_id: UUID, skip: int = 0, limit: int = 100
    ) -> tuple[list[Document], int]:
        project_service.get_project(db, user, project_id)
        base_filter = (Document.project_id == project_id) & (Document.user_id == user.id)
        total = db.scalar(
            select(func.count()).select_from(Document).where(base_filter)
        ) or 0
        items = list(
            db.scalars(
                select(Document)
                .where(base_filter)
                .options(selectinload(Document.chunks), selectinload(Document.knowledge))
                .order_by(Document.created_at.desc())
                .offset(skip)
                .limit(limit)
            ).all()
        )
        return items, total

    def get_document(self, db: Session, user: User, project_id: UUID, document_id: UUID) -> Document:
        project_service.get_project(db, user, project_id)
        document = db.scalar(
            select(Document)
            .options(selectinload(Document.chunks), selectinload(Document.knowledge))
            .where(Document.id == document_id)
        )
        if document is None or document.project_id != project_id:
            raise not_found("Document")
        if document.user_id != user.id:
            raise forbidden()
        return document

    async def create_document(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        file: UploadFile,
        title: str | None = None,
        background_tasks: BackgroundTasks | None = None,
    ) -> Document:
        project = project_service.get_project(db, user, project_id)

        if file.content_type not in ALLOWED_MIME_TYPES:
            raise bad_request(
                "Unsupported file type. Allowed: PDF, DOCX, TXT, CSV, XLSX. "
                f"Got: {file.content_type}"
            )

        original_filename = self._sanitize_filename(file.filename or "upload")
        extension = Path(original_filename).suffix.lower()
        if extension not in settings.allowed_upload_extensions_list:
            raise bad_request(
                "Unsupported file extension. Allowed: "
                + ", ".join(settings.allowed_upload_extensions_list)
            )

        if title and len(title.strip()) > 200:
            raise bad_request("Title is too long. Maximum length is 200 characters.")

        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise bad_request(f"File exceeds maximum size of {settings.max_upload_size_mb} MB")
        if len(content) == 0:
            raise bad_request("File is empty")

        document_id = uuid4()
        storage_path = storage.save(user.id, project.id, document_id, original_filename, content)

        document = Document(
            id=document_id,
            project_id=project.id,
            user_id=user.id,
            title=title or original_filename,
            original_filename=original_filename,
            mime_type=file.content_type or "application/octet-stream",
            file_size=len(content),
            storage_path=storage_path,
            status=DocumentStatus.pending,
        )
        db.add(document)
        try:
            workspace_service.log_activity(
                db,
                user,
                ActivityType.document_uploaded,
                f"Uploaded document: {title or original_filename}",
                project_id=project.id,
                document_id=document.id,
            )
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            storage.delete(storage_path)
            raise
        db.refresh(document)

        if background_tasks is not None:
            background_tasks.add_task(run_document_processing, document.id)

        return document

    def delete_document(self, db: Session, user: User, project_id: UUID, document_id: UUID) -> None:
        document = self.get_document(db, user, project_id, document_id)
        storage.delete(document.storage_path)
        db.delete(document)
        db.commit()

    def read_document_file(
        self, db: Session, user: User, project_id: UUID, document_id: UUID
    ) -> tuple[Document, bytes]:
        document = self.get_document(db, user, project_id, document_id)
        try:
            content = storage.read(document.storage_path)
        except FileNotFoundError as exc:
            raise not_found("Document file") from exc
        return document, content

    def get_document_text(
        self, db: Session, user: User, project_id: UUID, document_id: UUID
    ) -> Document:
        document = self.get_document(db, user, project_id, document_id)
        if document.status != DocumentStatus.completed:
            raise bad_request("Document text is available only after processing completes")
        if not document.extracted_text:
            raise not_found("Extracted text")
        return document

    def get_document_tables(
        self, db: Session, user: User, project_id: UUID, document_id: UUID
    ) -> Document:
        document = self.get_document(db, user, project_id, document_id)
        if document.status != DocumentStatus.completed:
            raise bad_request("Document tables are available only after processing completes")
        return document

    def get_processing_logs(
        self, db: Session, user: User, project_id: UUID, document_id: UUID
    ) -> list[DocumentProcessingLog]:
        document = self.get_document(db, user, project_id, document_id)
        return list(
            db.scalars(
                select(DocumentProcessingLog)
                .where(DocumentProcessingLog.document_id == document.id)
                .order_by(DocumentProcessingLog.created_at.asc())
            ).all()
        )

    def build_trust_badges(self, document: Document) -> list[DocumentTrustBadgeRead]:
        metadata = document.metadata_ or {}
        badges: list[DocumentTrustBadgeRead] = []

        if document.status == DocumentStatus.completed and document.chunks:
            badges.append(
                DocumentTrustBadgeRead(
                    id="indexed",
                    label="Indexed",
                    tone="success",
                    detail=f"{len(document.chunks)} chunks searchable",
                )
            )

        if document.status == DocumentStatus.completed and document.extracted_text:
            badges.append(
                DocumentTrustBadgeRead(
                    id="searchable",
                    label="Fully Searchable",
                    tone="success",
                    detail="Text extracted and available for retrieval",
                )
            )

        ocr_quality = metadata.get("ocr_quality") or metadata.get("ocr_confidence")
        if isinstance(ocr_quality, (int, float)):
            badges.append(
                DocumentTrustBadgeRead(
                    id="ocr_quality",
                    label="OCR Excellent" if float(ocr_quality) >= 0.85 else "OCR Low Quality",
                    tone="success" if float(ocr_quality) >= 0.85 else "warning",
                    detail=f"Quality score {round(float(ocr_quality) * 100)}%",
                )
            )
        elif metadata.get("extraction_method"):
            badges.append(
                DocumentTrustBadgeRead(
                    id="ocr_available",
                    label="OCR Available",
                    tone="info",
                    detail=str(metadata.get("extraction_method")),
                )
            )

        metadata_keys = {"document_type", "extraction_method", "processing_time"}
        missing_metadata = sorted(key for key in metadata_keys if not metadata.get(key))
        badges.append(
            DocumentTrustBadgeRead(
                id="metadata",
                label="Metadata Complete" if not missing_metadata else "Metadata Missing",
                tone="success" if not missing_metadata else "warning",
                detail=(
                    "Core metadata fields present"
                    if not missing_metadata
                    else f"Missing: {', '.join(missing_metadata)}"
                ),
            )
        )

        if document.knowledge and document.knowledge.status.value == "completed":
            badges.append(
                DocumentTrustBadgeRead(
                    id="summarized",
                    label="Summarized",
                    tone="success",
                    detail="AI knowledge extraction completed",
                )
            )
        elif document.status == DocumentStatus.completed:
            badges.append(
                DocumentTrustBadgeRead(
                    id="summary_pending",
                    label="Summary Pending",
                    tone="neutral",
                    detail="Knowledge extraction not ready yet",
                )
            )

        if document.status == DocumentStatus.failed:
            badges.append(
                DocumentTrustBadgeRead(
                    id="processing_failed",
                    label="Processing Warning",
                    tone="error",
                    detail=document.error_message or "Document processing failed",
                )
            )

        return badges


document_service = DocumentService()
