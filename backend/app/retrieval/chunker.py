from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TextChunk:
    index: int
    text: str
    metadata: dict[str, Any]


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[TextChunk]:
    normalized = text.strip()
    if not normalized:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be non-negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    chunks: list[TextChunk] = []
    start = 0
    index = 0
    text_length = len(normalized)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        if end < text_length:
            end = _find_split_point(normalized, start, end)

        chunk_text_value = normalized[start:end].strip()
        if chunk_text_value:
            chunks.append(
                TextChunk(
                    index=index,
                    text=chunk_text_value,
                    metadata={
                        "start_offset": start,
                        "end_offset": end,
                        "char_count": len(chunk_text_value),
                    },
                )
            )
            index += 1

        if end >= text_length:
            break

        start = max(end - chunk_overlap, start + 1)

    return chunks


def _find_split_point(text: str, start: int, end: int) -> int:
    window = text[start:end]
    for separator in ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " "):
        split_at = window.rfind(separator)
        if split_at > len(window) * 0.5:
            return start + split_at + len(separator)
    return end
