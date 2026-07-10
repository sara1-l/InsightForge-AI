import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ProcessingEventType(str, enum.Enum):
    upload_started = "upload_started"
    extraction_started = "extraction_started"
    extraction_completed = "extraction_completed"
    ocr_triggered = "ocr_triggered"
    ocr_completed = "ocr_completed"
    table_extraction_completed = "table_extraction_completed"
    chunking_started = "chunking_started"
    chunking_completed = "chunking_completed"
    embedding_started = "embedding_started"
    embedding_completed = "embedding_completed"
    indexing_completed = "indexing_completed"
    indexing_failed = "indexing_failed"
    knowledge_extraction_started = "knowledge_extraction_started"
    knowledge_extraction_completed = "knowledge_extraction_completed"
    knowledge_extraction_failed = "knowledge_extraction_failed"
    processing_completed = "processing_completed"
    processing_failed = "processing_failed"


class DocumentProcessingLog(Base):
    __tablename__ = "document_processing_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    event_type: Mapped[ProcessingEventType] = mapped_column(
        Enum(ProcessingEventType, name="processing_event_type"),
        nullable=False,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship("Document", back_populates="processing_logs")


from app.models.document import Document  # noqa: E402
