import httpx

from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class CrossrefProvider:
    provider_id = "crossref"
    display_name = "Crossref"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        params = {
            "query": query,
            "rows": min(max_results, 20),
            "select": "DOI,title,author,published,abstract,is-referenced-by-count,URL,type",
        }
        headers = {"User-Agent": "InsightForgeAI/1.0 (mailto:support@insightforge.ai)"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://api.crossref.org/works",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for work in payload.get("message", {}).get("items") or []:
            doi = work.get("DOI")
            if not doi:
                continue
            title_list = work.get("title") or []
            title = title_list[0] if title_list else "Untitled"
            authors = []
            for author in work.get("author") or []:
                given = author.get("given", "")
                family = author.get("family", "")
                name = f"{given} {family}".strip()
                if name:
                    authors.append(name)
            pub_parts = work.get("published") or {}
            date_parts = pub_parts.get("date-parts", [[]])[0]
            pub_date = "-".join(str(p) for p in date_parts[:3]) if date_parts else None
            doc_type = DiscoveryDocumentType.research_paper
            work_type = (work.get("type") or "").lower()
            if "report" in work_type:
                doc_type = DiscoveryDocumentType.government_report
            items.append(
                DiscoveryResultItem(
                    external_id=f"crossref:{doi}",
                    source=DiscoverySourceType.crossref,
                    title=title,
                    authors=authors,
                    publication_date=pub_date,
                    abstract=(work.get("abstract") or "")[:1200] or None,
                    document_type=doc_type,
                    url=work.get("URL") or f"https://doi.org/{doi}",
                    pdf_url=None,
                    trust_score=0.88,
                    tags=["academic", "crossref", work_type or "publication"],
                    citation_count=work.get("is-referenced-by-count"),
                    metadata={"doi": doi, "type": work_type},
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        return None
