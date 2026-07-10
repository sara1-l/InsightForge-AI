from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType

SAMPLE_ABSTRACT = (
    "This paper surveys coastal monitoring systems using computer vision and deep learning. "
    "Results show improved detection accuracy and lower false positives in field deployments."
)


class FakeDiscoveryProvider:
    provider_id = "fake"
    display_name = "Fake Provider"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        return [
            DiscoveryResultItem(
                external_id="fake:paper-1",
                source=DiscoverySourceType.arxiv,
                title=f"Coastal AI Monitoring: {query}",
                authors=["Jane Researcher", "John Analyst"],
                publication_date="2024-06-01",
                abstract=SAMPLE_ABSTRACT,
                document_type=DiscoveryDocumentType.research_paper,
                url="https://example.com/paper-1",
                pdf_url=None,
                trust_score=0.9,
                tags=["academic", "computer vision"],
                citation_count=42,
            ),
            DiscoveryResultItem(
                external_id="fake:repo-1",
                source=DiscoverySourceType.github,
                title=f"vision-{query.replace(' ', '-').lower()}",
                authors=["open-source-lab"],
                publication_date="2025-01-15",
                abstract="Open source toolkit for coastal vision pipelines.",
                document_type=DiscoveryDocumentType.technical_documentation,
                url="https://github.com/example/vision-toolkit",
                pdf_url=None,
                trust_score=0.78,
                tags=["github", "python"],
                citation_count=120,
            ),
        ][:max_results]

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        return None
