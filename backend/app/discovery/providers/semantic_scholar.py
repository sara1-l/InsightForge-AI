import httpx

from app.core.config import settings
from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class SemanticScholarProvider:
    provider_id = "semantic_scholar"
    display_name = "Semantic Scholar"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        headers = {}
        if settings.semantic_scholar_api_key:
            headers["x-api-key"] = settings.semantic_scholar_api_key

        params = {
            "query": query,
            "limit": min(max_results, 20),
            "fields": "title,abstract,authors,year,citationCount,externalIds,url,openAccessPdf",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://api.semanticscholar.org/graph/v1/paper/search",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for paper in payload.get("data") or []:
            paper_id = paper.get("paperId")
            if not paper_id:
                continue
            authors = [author.get("name", "") for author in paper.get("authors") or []]
            open_pdf = (paper.get("openAccessPdf") or {}).get("url")
            year = paper.get("year")
            items.append(
                DiscoveryResultItem(
                    external_id=f"semantic_scholar:{paper_id}",
                    source=DiscoverySourceType.semantic_scholar,
                    title=paper.get("title") or "Untitled",
                    authors=[a for a in authors if a],
                    publication_date=str(year) if year else None,
                    abstract=(paper.get("abstract") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.research_paper,
                    url=paper.get("url") or f"https://www.semanticscholar.org/paper/{paper_id}",
                    pdf_url=open_pdf,
                    trust_score=0.9,
                    tags=["academic", "semantic scholar"],
                    citation_count=paper.get("citationCount"),
                    metadata={"paper_id": paper_id, "doi": (paper.get("externalIds") or {}).get("DOI")},
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        if not item.pdf_url:
            return None
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            response = await client.get(item.pdf_url)
            if response.status_code != 200:
                return None
            return response.content
