import httpx

from app.core.config import settings
from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class NewsProvider:
    provider_id = "news"
    display_name = "News"
    enabled = bool(settings.news_api_key)

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        if not settings.news_api_key:
            return []
        params = {
            "q": query,
            "pageSize": min(max_results, 20),
            "language": "en",
            "sortBy": "relevancy",
            "apiKey": settings.news_api_key,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get("https://newsapi.org/v2/everything", params=params)
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for article in payload.get("articles") or []:
            url = article.get("url")
            if not url:
                continue
            source_name = (article.get("source") or {}).get("name", "News")
            items.append(
                DiscoveryResultItem(
                    external_id=f"news:{hash(url) & 0xFFFFFFFF:08x}",
                    source=DiscoverySourceType.news,
                    title=article.get("title") or "Untitled",
                    authors=[article.get("author")] if article.get("author") else [],
                    publication_date=(article.get("publishedAt") or "")[:10] or None,
                    abstract=(article.get("description") or article.get("content") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.news,
                    url=url,
                    pdf_url=None,
                    trust_score=0.65,
                    tags=["news", source_name.lower()],
                    metadata={"source": source_name},
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        if not item.abstract:
            return None
        text = f"# {item.title}\n\nSource: {item.url}\n\n{item.abstract}"
        return text.encode("utf-8")
