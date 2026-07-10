from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


@dataclass
class DiscoveryResultItem:
    external_id: str
    source: DiscoverySourceType
    title: str
    authors: list[str]
    publication_date: str | None
    abstract: str | None
    document_type: DiscoveryDocumentType
    url: str
    pdf_url: str | None
    trust_score: float
    tags: list[str] = field(default_factory=list)
    citation_count: int | None = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "external_id": self.external_id,
            "source": self.source.value,
            "title": self.title,
            "authors": self.authors,
            "publication_date": self.publication_date,
            "abstract": self.abstract,
            "document_type": self.document_type.value,
            "url": self.url,
            "pdf_url": self.pdf_url,
            "trust_score": self.trust_score,
            "tags": self.tags,
            "citation_count": self.citation_count,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DiscoveryResultItem":
        return cls(
            external_id=data["external_id"],
            source=DiscoverySourceType(data["source"]),
            title=data["title"],
            authors=data.get("authors") or [],
            publication_date=data.get("publication_date"),
            abstract=data.get("abstract"),
            document_type=DiscoveryDocumentType(data["document_type"]),
            url=data["url"],
            pdf_url=data.get("pdf_url"),
            trust_score=float(data.get("trust_score", 0.5)),
            tags=data.get("tags") or [],
            citation_count=data.get("citation_count"),
            metadata=data.get("metadata") or {},
        )


class DiscoveryProvider(Protocol):
    provider_id: str
    display_name: str
    enabled: bool

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        ...

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        ...


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt, length in (("%Y-%m-%d", 10), ("%Y-%m", 7), ("%Y", 4)):
        try:
            return datetime.strptime(value[:length], fmt)
        except ValueError:
            continue
    return None
