import io

from docx import Document as DocxDocument

from app.processing.types import ExtractionResult


class DocxExtractor:
    def extract(self, content: bytes) -> ExtractionResult:
        try:
            document = DocxDocument(io.BytesIO(content))
        except Exception as exc:
            raise ValueError(f"Corrupted or unreadable DOCX: {exc}") from exc

        paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        if not text.strip():
            raise ValueError("DOCX contains no extractable text")

        return ExtractionResult(
            text=text,
            page_count=None,
            extraction_method="text",
        )
