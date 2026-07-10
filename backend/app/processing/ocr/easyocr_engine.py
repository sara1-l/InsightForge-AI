import io
import logging
from typing import Any

import fitz
import numpy as np
from PIL import Image

from app.core.config import settings
from app.processing.types import ExtractionResult

logger = logging.getLogger(__name__)

_reader: Any = None


def _get_reader() -> Any:
    global _reader
    if _reader is None:
        import easyocr

        languages = [lang.strip() for lang in settings.ocr_languages.split(",") if lang.strip()]
        _reader = easyocr.Reader(languages, gpu=False, verbose=False)
    return _reader


class OCREngine:
    def extract_from_pdf(self, content: bytes) -> ExtractionResult:
        if not settings.ocr_enabled:
            raise ValueError("OCR is disabled but document requires OCR")

        try:
            doc = fitz.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Unable to open PDF for OCR: {exc}") from exc

        if doc.is_encrypted:
            doc.close()
            raise ValueError("Encrypted PDFs cannot be processed with OCR")

        reader = _get_reader()
        page_texts: list[str] = []
        confidences: list[float] = []

        for page_index, page in enumerate(doc):
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            image = Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("RGB")
            image_array = np.array(image)
            results = reader.readtext(image_array, detail=1)

            lines: list[str] = []
            for item in results:
                if len(item) >= 3:
                    text = str(item[1]).strip()
                    confidence = float(item[2])
                    if text:
                        lines.append(text)
                        confidences.append(confidence)

            page_text = "\n".join(lines).strip()
            if page_text:
                page_texts.append(page_text)
            logger.info("OCR processed page %s/%s", page_index + 1, doc.page_count)

        page_count = doc.page_count
        doc.close()

        text = "\n\n".join(page_texts).strip()
        if not text:
            raise ValueError("OCR did not extract any text from the scanned PDF")

        avg_confidence = sum(confidences) / len(confidences) if confidences else None
        return ExtractionResult(
            text=text,
            page_count=page_count,
            extraction_method="ocr",
            ocr_confidence=avg_confidence,
        )
