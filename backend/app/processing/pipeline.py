import logging
import time
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.document import Document, DocumentStatus
from app.models.document_processing_log import DocumentProcessingLog, ProcessingEventType
from app.processing.extractors.csv_extractor import CSVExtractor
from app.processing.extractors.docx_extractor import DocxExtractor
from app.processing.extractors.excel_extractor import ExcelExtractor
from app.processing.extractors.pdf_extractor import PDFExtractor
from app.processing.extractors.txt_extractor import TxtExtractor
from app.processing.ocr.easyocr_engine import OCREngine
from app.processing.tables.pdf_tables import PDFTableExtractor
from app.processing.types import ExtractionResult, TableExtractionResult
from app.processing.utils import detect_document_type
from app.storage.local import storage

logger = logging.getLogger(__name__)


class DocumentProcessingPipeline:
    def __init__(self) -> None:
        self.pdf_extractor = PDFExtractor()
        self.docx_extractor = DocxExtractor()
        self.txt_extractor = TxtExtractor()
        self.csv_extractor = CSVExtractor()
        self.excel_extractor = ExcelExtractor()
        self.ocr_engine = OCREngine()
        self.pdf_table_extractor = PDFTableExtractor()

    def process_document(self, document_id: UUID) -> None:
        db = SessionLocal()
        started_at = time.perf_counter()
        try:
            document = db.get(Document, document_id)
            if document is None:
                logger.warning("Document %s not found for processing", document_id)
                return

            document.status = DocumentStatus.processing
            document.error_message = None
            self._log(db, document, ProcessingEventType.upload_started, "Document upload recorded")
            self._log(db, document, ProcessingEventType.extraction_started, "Starting text extraction")
            db.commit()

            content = storage.read(document.storage_path)
            document_type = detect_document_type(document.mime_type, document.original_filename)

            extraction = self._extract_text(
                document_type, content, db, document, document.original_filename
            )
            tables = self._extract_tables(
                document_type, content, db, document, document.original_filename
            )

            if not extraction.text.strip():
                raise ValueError("No text could be extracted from the document")

            processing_time = round(time.perf_counter() - started_at, 3)
            metadata = self._build_metadata(
                document=document,
                document_type=document_type,
                extraction=extraction,
                table_count=len(tables.tables),
                processing_time=processing_time,
            )

            document.extracted_text = extraction.text
            document.tables_data = tables.tables
            document.metadata_ = metadata
            document.status = DocumentStatus.completed
            document.error_message = None

            self._log(
                db,
                document,
                ProcessingEventType.processing_completed,
                "Document processing completed successfully",
                {"processing_time_seconds": processing_time},
            )
            db.commit()

            from app.services.indexing_service import indexing_service

            indexing_service.index_document(db, document_id)

            from app.services.knowledge_extraction_service import knowledge_extraction_service

            knowledge_extraction_service.extract_document(db, document_id)
        except Exception as exc:
            db.rollback()
            document = db.get(Document, document_id)
            if document is not None:
                document.status = DocumentStatus.failed
                document.error_message = str(exc)
                self._log(
                    db,
                    document,
                    ProcessingEventType.processing_failed,
                    "Document processing failed",
                    {"error": str(exc)},
                )
                db.commit()
            logger.exception("Processing failed for document %s", document_id)
        finally:
            db.close()

    def _extract_text(
        self,
        document_type: str,
        content: bytes,
        db: Session,
        document: Document,
        filename: str = "",
    ) -> ExtractionResult:
        if document_type == "pdf":
            extraction = self.pdf_extractor.extract(content)
            if len(extraction.text.strip()) < settings.ocr_text_threshold:
                self._log(
                    db,
                    document,
                    ProcessingEventType.ocr_triggered,
                    "Text below threshold; running OCR fallback",
                    {"text_length": len(extraction.text.strip()), "threshold": settings.ocr_text_threshold},
                )
                db.commit()
                extraction = self.ocr_engine.extract_from_pdf(content)
                self._log(
                    db,
                    document,
                    ProcessingEventType.ocr_completed,
                    "OCR extraction completed",
                    {
                        "ocr_confidence": extraction.ocr_confidence,
                        "text_length": len(extraction.text),
                    },
                )
        elif document_type == "docx":
            extraction = self.docx_extractor.extract(content)
        elif document_type == "txt":
            extraction = self.txt_extractor.extract(content)
        elif document_type == "csv":
            extraction = self.csv_extractor.extract(content)
        elif document_type == "excel":
            extraction = self.excel_extractor.extract(content, filename or document.original_filename)
        else:
            raise ValueError(f"Unsupported document type: {document_type}")

        self._log(
            db,
            document,
            ProcessingEventType.extraction_completed,
            "Text extraction completed",
            {
                "extraction_method": extraction.extraction_method,
                "text_length": len(extraction.text),
            },
        )
        db.commit()
        return extraction

    def _extract_tables(
        self,
        document_type: str,
        content: bytes,
        db: Session,
        document: Document,
        filename: str = "",
    ) -> TableExtractionResult:
        if document_type == "pdf":
            tables = self.pdf_table_extractor.extract(content)
        elif document_type == "csv":
            tables = self.csv_extractor.extract_tables(content)
        elif document_type == "excel":
            tables = self.excel_extractor.extract_tables(
                content, filename or document.original_filename
            )
        else:
            tables = TableExtractionResult(tables=[])

        self._log(
            db,
            document,
            ProcessingEventType.table_extraction_completed,
            "Table extraction completed",
            {"table_count": len(tables.tables)},
        )
        db.commit()
        return tables

    def _build_metadata(
        self,
        document: Document,
        document_type: str,
        extraction: ExtractionResult,
        table_count: int,
        processing_time: float,
    ) -> dict[str, Any]:
        metadata: dict[str, Any] = {
            "title": document.title,
            "filename": document.original_filename,
            "page_count": extraction.page_count,
            "file_size": document.file_size,
            "upload_date": document.created_at.isoformat() if document.created_at else None,
            "document_type": document_type,
            "extraction_method": extraction.extraction_method,
            "processing_time": processing_time,
            "table_count": table_count,
            "text_length": len(extraction.text),
        }
        if extraction.ocr_confidence is not None:
            metadata["ocr_confidence"] = round(extraction.ocr_confidence, 4)
        metadata.update(extraction.metadata)
        return metadata

    def _log(
        self,
        db: Session,
        document: Document,
        event_type: ProcessingEventType,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        db.add(
            DocumentProcessingLog(
                document_id=document.id,
                event_type=event_type,
                message=message,
                details=details or {},
            )
        )


processing_pipeline = DocumentProcessingPipeline()


def run_document_processing(document_id: UUID) -> None:
    processing_pipeline.process_document(document_id)
