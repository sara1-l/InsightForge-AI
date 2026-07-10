import logging
import xml.etree.ElementTree as ET

import httpx

from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType

logger = logging.getLogger(__name__)

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


class ArxivProvider:
    provider_id = "arxiv"
    display_name = "arXiv"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get("https://export.arxiv.org/api/query", params=params)
            response.raise_for_status()
            return self._parse_feed(response.text)

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        if not item.pdf_url:
            return None
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            response = await client.get(item.pdf_url)
            response.raise_for_status()
            return response.content

    def _parse_feed(self, xml_text: str) -> list[DiscoveryResultItem]:
        root = ET.fromstring(xml_text)
        items: list[DiscoveryResultItem] = []
        for entry in root.findall("atom:entry", ATOM_NS):
            arxiv_id = entry.find("atom:id", ATOM_NS).text.split("/abs/")[-1]
            title = (entry.find("atom:title", ATOM_NS).text or "").strip().replace("\n", " ")
            summary = (entry.find("atom:summary", ATOM_NS).text or "").strip()
            published = entry.find("atom:published", ATOM_NS)
            pub_date = published.text[:10] if published is not None and published.text else None
            authors = [
                author.find("atom:name", ATOM_NS).text
                for author in entry.findall("atom:author", ATOM_NS)
                if author.find("atom:name", ATOM_NS) is not None
            ]
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
            items.append(
                DiscoveryResultItem(
                    external_id=f"arxiv:{arxiv_id}",
                    source=DiscoverySourceType.arxiv,
                    title=title,
                    authors=authors,
                    publication_date=pub_date,
                    abstract=summary[:1200] if summary else None,
                    document_type=DiscoveryDocumentType.research_paper,
                    url=f"https://arxiv.org/abs/{arxiv_id}",
                    pdf_url=pdf_url,
                    trust_score=0.92,
                    tags=["academic", "preprint", "arxiv"],
                    metadata={"arxiv_id": arxiv_id},
                )
            )
        return items
