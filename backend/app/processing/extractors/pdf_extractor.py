import io

import fitz

from app.processing.types import ExtractionResult


class PDFExtractor:
    def extract(self, content: bytes) -> ExtractionResult:
        try:
            doc = fitz.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Corrupted or unreadable PDF: {exc}") from exc

        if doc.is_encrypted:
            doc.close()
            raise ValueError("Encrypted PDFs are not supported")

        if doc.page_count == 0:
            doc.close()
            raise ValueError("PDF contains no pages")

        parts: list[str] = []
        for page in doc:
            parts.append(page.get_text("text"))

        page_count = doc.page_count
        doc.close()

        text = "\n".join(part.strip() for part in parts if part.strip())
        return ExtractionResult(
            text=text,
            page_count=page_count,
            extraction_method="text",
        )
