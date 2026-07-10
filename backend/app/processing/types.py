from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExtractionResult:
    text: str
    page_count: int | None = None
    extraction_method: str = "text"
    ocr_confidence: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TableExtractionResult:
    tables: list[dict[str, Any]] = field(default_factory=list)
