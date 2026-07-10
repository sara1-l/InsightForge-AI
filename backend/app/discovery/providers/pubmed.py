import logging
import xml.etree.ElementTree as ET

import httpx

from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType

logger = logging.getLogger(__name__)


class PubMedProvider:
    provider_id = "pubmed"
    display_name = "PubMed"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            search_response = await client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
                params={
                    "db": "pubmed",
                    "term": query,
                    "retmax": min(max_results, 20),
                    "retmode": "json",
                    "sort": "relevance",
                },
            )
            search_response.raise_for_status()
            ids = search_response.json().get("esearchresult", {}).get("idlist") or []
            if not ids:
                return []

            fetch_response = await client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
                params={
                    "db": "pubmed",
                    "id": ",".join(ids),
                    "retmode": "xml",
                },
            )
            fetch_response.raise_for_status()
            return self._parse_xml(fetch_response.text)

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        return None

    def _parse_xml(self, xml_text: str) -> list[DiscoveryResultItem]:
        root = ET.fromstring(xml_text)
        items: list[DiscoveryResultItem] = []
        for article in root.findall(".//PubmedArticle"):
            pmid_el = article.find(".//PMID")
            if pmid_el is None or not pmid_el.text:
                continue
            pmid = pmid_el.text
            title_el = article.find(".//ArticleTitle")
            title = title_el.text if title_el is not None and title_el.text else "Untitled"
            abstract_parts = [
                el.text for el in article.findall(".//AbstractText") if el.text
            ]
            abstract = " ".join(abstract_parts)[:1200] if abstract_parts else None
            authors = []
            for author in article.findall(".//Author"):
                last = author.find("LastName")
                fore = author.find("ForeName")
                if last is not None and last.text:
                    name = last.text
                    if fore is not None and fore.text:
                        name = f"{fore.text} {name}"
                    authors.append(name)
            pub_date = None
            pub_el = article.find(".//PubDate")
            if pub_el is not None:
                year = pub_el.find("Year")
                month = pub_el.find("Month")
                day = pub_el.find("Day")
                parts = [el.text for el in (year, month, day) if el is not None and el.text]
                pub_date = "-".join(parts) if parts else None
            items.append(
                DiscoveryResultItem(
                    external_id=f"pubmed:{pmid}",
                    source=DiscoverySourceType.pubmed,
                    title=title,
                    authors=authors,
                    publication_date=pub_date,
                    abstract=abstract,
                    document_type=DiscoveryDocumentType.research_paper,
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    pdf_url=None,
                    trust_score=0.93,
                    tags=["medical", "pubmed", "academic"],
                    metadata={"pmid": pmid},
                )
            )
        return items
