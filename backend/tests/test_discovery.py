import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentStatus
from app.processing.pipeline import run_document_processing
from tests.fake_discovery import FakeDiscoveryProvider, SAMPLE_ABSTRACT


def _create_project(client, auth_headers):
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Discovery Project"},
    )
    return response.json()["id"]


@pytest.fixture
def mock_discovery_providers(monkeypatch: pytest.MonkeyPatch):
    fake = FakeDiscoveryProvider()

    def registry():
        return {"fake": fake, "arxiv": fake, "github": fake}

    monkeypatch.setattr("app.discovery.registry.get_provider_registry", registry)
    monkeypatch.setattr("app.services.discovery_service.get_provider_registry", registry)
    monkeypatch.setattr("app.services.discovery_import_service.get_provider_registry", registry)

    async def fetch_text_pdf(self, item: DiscoveryResultItem) -> bytes | None:
        if item.external_id == "fake:paper-1":
            return f"# {item.title}\n\n{SAMPLE_ABSTRACT}".encode()
        return None

    monkeypatch.setattr(FakeDiscoveryProvider, "fetch_pdf", fetch_text_pdf)
    return fake


def test_list_discovery_providers(client, auth_headers):
    response = client.get("/api/v1/discovery/providers", headers=auth_headers)
    assert response.status_code == 200
    providers = response.json()
    assert isinstance(providers, list)
    assert any(p["id"] == "arxiv" for p in providers)


def test_discovery_search(client, auth_headers, mock_discovery_providers):
    response = client.post(
        "/api/v1/discovery/search",
        headers=auth_headers,
        json={"topic": "Computer Vision", "sort_by": "relevance"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["topic"] == "Computer Vision"
    assert data["total_results"] >= 1
    assert data["search_id"]
    assert data["overview"] is not None
    assert data["related_topics"] is not None
    assert any("external_id" in r for r in data["results"])


def test_discovery_history(client, auth_headers, mock_discovery_providers):
    client.post(
        "/api/v1/discovery/search",
        headers=auth_headers,
        json={"topic": "Healthcare AI"},
    )
    response = client.get("/api/v1/discovery/history", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["recent"]) >= 1


def test_discovery_import_and_rag(client, auth_headers, db: Session, mock_discovery_providers):
    project_id = _create_project(client, auth_headers)

    search_response = client.post(
        "/api/v1/discovery/search",
        headers=auth_headers,
        json={"topic": "Coastal Monitoring"},
    )
    search_data = search_response.json()
    external_id = search_data["results"][0]["external_id"]

    import_response = client.post(
        "/api/v1/discovery/import",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "search_id": search_data["search_id"],
            "items": [{"external_id": external_id}],
        },
    )
    assert import_response.status_code == 200
    imports = import_response.json()["imports"]
    assert len(imports) == 1
    assert imports[0]["status"] in {"processing", "completed", "downloading"}

    document = db.scalar(select(Document).where(Document.project_id == project_id))
    assert document is not None
    assert "Coastal" in document.title

    run_document_processing(document.id)
    db.expire_all()
    refreshed = db.get(Document, document.id)
    assert refreshed is not None
    assert refreshed.status == DocumentStatus.completed
    assert refreshed.extracted_text
    assert "coastal" in refreshed.extracted_text.lower()

    search_rag = client.post(
        "/api/v1/search/semantic",
        headers=auth_headers,
        json={"query": "coastal monitoring detection accuracy", "project_id": project_id, "top_k": 5},
    )
    assert search_rag.status_code == 200
    rag_results = search_rag.json()["results"]
    assert len(rag_results) >= 1


def test_discovery_filter_document_types(client, auth_headers, mock_discovery_providers):
    response = client.post(
        "/api/v1/discovery/search",
        headers=auth_headers,
        json={
            "topic": "Computer Vision",
            "document_types": ["research_paper"],
        },
    )
    assert response.status_code == 200
    for result in response.json()["results"]:
        assert result["document_type"] == "research_paper"
