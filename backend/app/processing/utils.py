from pathlib import Path

MIME_TO_DOCUMENT_TYPE = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
    "text/csv": "csv",
    "application/csv": "csv",
    # Legacy Excel MIME is also used by some browsers for CSV — prefer extension when present.
    "application/vnd.ms-excel": "csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "excel",
}

EXTENSION_TO_DOCUMENT_TYPE = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".txt": "txt",
    ".csv": "csv",
    ".xlsx": "excel",
    ".xls": "excel",
}


def detect_document_type(mime_type: str, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    # Spreadsheet extensions win over ambiguous MIME (e.g. application/vnd.ms-excel).
    if ext in {".xlsx", ".xls"}:
        return "excel"
    if mime_type in MIME_TO_DOCUMENT_TYPE:
        return MIME_TO_DOCUMENT_TYPE[mime_type]
    if ext in EXTENSION_TO_DOCUMENT_TYPE:
        return EXTENSION_TO_DOCUMENT_TYPE[ext]
    raise ValueError(f"Unsupported document type: {mime_type} ({filename})")
