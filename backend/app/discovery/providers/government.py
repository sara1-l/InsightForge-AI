import httpx

from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType

NASA_SEARCH_URL = "https://images-api.nasa.gov/search"


class GovernmentProvider:
    """Aggregates trusted public-sector sources (NASA, World Bank indicators)."""

    provider_id = "government"
    display_name = "Government & Public Sector"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        items: list[DiscoveryResultItem] = []
        items.extend(await self._search_nasa(query, max_results // 2 + 1))
        items.extend(await self._search_world_bank(query, max_results // 2 + 1))
        return items[:max_results]

    async def _search_nasa(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        params = {"q": query, "media_type": "image,video,audio", "page_size": min(max_results, 10)}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(NASA_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for item in payload.get("collection", {}).get("items") or []:
            data = (item.get("data") or [{}])[0]
            nasa_id = data.get("nasa_id")
            if not nasa_id:
                continue
            items.append(
                DiscoveryResultItem(
                    external_id=f"nasa:{nasa_id}",
                    source=DiscoverySourceType.government,
                    title=data.get("title") or nasa_id,
                    authors=["NASA"],
                    publication_date=(data.get("date_created") or "")[:10] or None,
                    abstract=(data.get("description") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.government_report,
                    url=f"https://images.nasa.gov/details-{nasa_id}",
                    pdf_url=None,
                    trust_score=0.9,
                    tags=["nasa", "government", "public sector"],
                    metadata={"nasa_id": nasa_id, "center": data.get("center")},
                )
            )
        return items

    async def _search_world_bank(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        params = {"format": "json", "q": query, "per_page": min(max_results, 10)}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://search.worldbank.org/api/v2/datacatalog",
                params=params,
            )
            if response.status_code != 200:
                return []
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        docs = payload.get("response", {}).get("docs") or []
        for doc in docs:
            doc_id = doc.get("id") or doc.get("datasetid")
            if not doc_id:
                continue
            items.append(
                DiscoveryResultItem(
                    external_id=f"worldbank:{doc_id}",
                    source=DiscoverySourceType.government,
                    title=doc.get("title") or doc.get("dataset_title") or str(doc_id),
                    authors=["World Bank"],
                    publication_date=(doc.get("date_update") or "")[:10] or None,
                    abstract=(doc.get("abstract") or doc.get("description") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.government_report,
                    url=doc.get("url") or f"https://datacatalog.worldbank.org/dataset/{doc_id}",
                    pdf_url=None,
                    trust_score=0.88,
                    tags=["world bank", "government", "dataset"],
                    metadata={"catalog_id": doc_id},
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        if not item.abstract:
            return None
        text = f"# {item.title}\n\n{item.abstract}\n\nSource: {item.url}"
        return text.encode("utf-8")
