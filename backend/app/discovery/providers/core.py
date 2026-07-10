import httpx

from app.core.config import settings
from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class CoreProvider:
    provider_id = "core"
    display_name = "CORE"
    enabled = bool(settings.core_api_key)

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        if not settings.core_api_key:
            return []
        headers = {"Authorization": f"Bearer {settings.core_api_key}"}
        params = {"q": query, "limit": min(max_results, 20)}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://api.core.ac.uk/v3/search/works",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for work in payload.get("results") or []:
            work_id = work.get("id")
            if work_id is None:
                continue
            authors = [author.get("name", "") for author in work.get("authors") or []]
            pdf_url = None
            for link in work.get("downloadUrl") or []:
                if isinstance(link, str):
                    pdf_url = link
                    break
            if not pdf_url and work.get("sourceFulltextUrls"):
                pdf_url = work["sourceFulltextUrls"][0]
            items.append(
                DiscoveryResultItem(
                    external_id=f"core:{work_id}",
                    source=DiscoverySourceType.core,
                    title=work.get("title") or "Untitled",
                    authors=[a for a in authors if a],
                    publication_date=str(work.get("yearPublished")) if work.get("yearPublished") else None,
                    abstract=(work.get("abstract") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.research_paper,
                    url=work.get("doi") and f"https://doi.org/{work['doi']}" or work.get("downloadUrl", [""])[0] if work.get("downloadUrl") else f"https://core.ac.uk/works/{work_id}",
                    pdf_url=pdf_url,
                    trust_score=0.87,
                    tags=["academic", "open access", "core"],
                    citation_count=work.get("citationCount"),
                    metadata={"core_id": work_id, "doi": work.get("doi")},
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
