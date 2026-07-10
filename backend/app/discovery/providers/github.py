import httpx

from app.core.config import settings
from app.discovery.base import DiscoveryResultItem
from app.discovery.types import DiscoveryDocumentType, DiscoverySourceType


class GitHubProvider:
    provider_id = "github"
    display_name = "GitHub"
    enabled = True

    async def search(self, query: str, max_results: int) -> list[DiscoveryResultItem]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.github_api_token:
            headers["Authorization"] = f"Bearer {settings.github_api_token}"

        params = {
            "q": f"{query} in:name,description,readme",
            "sort": "stars",
            "order": "desc",
            "per_page": min(max_results, 20),
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://api.github.com/search/repositories",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        items: list[DiscoveryResultItem] = []
        for repo in payload.get("items") or []:
            full_name = repo.get("full_name")
            if not full_name:
                continue
            stars = repo.get("stargazers_count", 0)
            items.append(
                DiscoveryResultItem(
                    external_id=f"github:{full_name}",
                    source=DiscoverySourceType.github,
                    title=repo.get("name") or full_name,
                    authors=[repo.get("owner", {}).get("login", "")],
                    publication_date=(repo.get("updated_at") or "")[:10] or None,
                    abstract=(repo.get("description") or "")[:1200] or None,
                    document_type=DiscoveryDocumentType.technical_documentation,
                    url=repo.get("html_url") or f"https://github.com/{full_name}",
                    pdf_url=None,
                    trust_score=min(0.75 + (stars / 10000), 0.85),
                    tags=["github", "open source", repo.get("language") or "code"],
                    citation_count=stars,
                    metadata={
                        "full_name": full_name,
                        "stars": stars,
                        "language": repo.get("language"),
                    },
                )
            )
        return items

    async def fetch_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        readme_url = f"{item.url}/blob/master/README.md"
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            raw_url = item.url.replace("github.com", "raw.githubusercontent.com") + "/master/README.md"
            response = await client.get(raw_url)
            if response.status_code != 200:
                response = await client.get(
                    item.url.replace("github.com", "raw.githubusercontent.com") + "/main/README.md"
                )
            if response.status_code != 200:
                return None
            return response.content
