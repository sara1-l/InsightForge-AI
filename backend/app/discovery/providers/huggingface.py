import httpx

from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class HuggingFaceProvider:
    provider_id = "huggingface"
    display_name = "Hugging Face Datasets"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        params = {"search": query, "limit": min(max_results, 20)}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://huggingface.co/api/datasets",
                params=params,
            )
            response.raise_for_status()
            datasets = response.json()

        items: list[DiscoveryResultItem] = []
        for dataset in datasets if isinstance(datasets, list) else []:
            dataset_id = dataset.get("id")
            if not dataset_id:
                continue
            downloads = dataset.get("downloads", 0)
            items.append(
                DiscoveryResultItem(
                    external_id=f"huggingface:{dataset_id}",
                    source=DiscoverySourceType.huggingface,
                    title=dataset_id.replace("/", " — "),
                    authors=[dataset.get("author", "")] if dataset.get("author") else [],
                    publication_date=(dataset.get("lastModified") or "")[:10] or None,
                    abstract=(dataset.get("description") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.dataset,
                    url=f"https://huggingface.co/datasets/{dataset_id}",
                    pdf_url=None,
                    trust_score=0.82,
                    tags=["dataset", "hugging face"] + (dataset.get("tags") or [])[:5],
                    citation_count=downloads,
                    metadata={"dataset_id": dataset_id, "downloads": downloads},
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        card_url = f"https://huggingface.co/datasets/{item.metadata.get('dataset_id', '')}/raw/main/README.md"
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(card_url)
            if response.status_code != 200:
                return None
            return response.content
