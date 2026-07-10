from app.processing.types import ExtractionResult


class TxtExtractor:
    def extract(self, content: bytes) -> ExtractionResult:
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                text = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Unable to decode text file")

        if not text.strip():
            raise ValueError("Text file is empty")

        return ExtractionResult(
            text=text.strip(),
            page_count=None,
            extraction_method="text",
        )
