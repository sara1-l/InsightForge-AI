import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.chat.confidence import compute_confidence, should_refuse_answer
from app.processing.pipeline import run_document_processing
from app.retrieval.ranking import find_match_highlights, group_results_by_document


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "RAG Quality Project"},
    )
    return response.json()["id"]


def _upload_and_process(
    client: TestClient,
    auth_headers: dict[str, str],
    db: Session,
    project_id: str,
    content: str,
    title: str = "Research Paper",
) -> str:
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": ("paper.txt", io.BytesIO(content.encode("utf-8")), "text/plain")},
        data={"title": title},
    )
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


def test_confidence_allows_medium_scores_without_refusal(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "confidence_refuse_threshold", 0.12)
    monkeypatch.setattr(settings, "confidence_medium_threshold", 0.28)
    monkeypatch.setattr(settings, "confidence_high_threshold", 0.55)
    chunks = [{"similarity_score": 0.32}]
    assert should_refuse_answer(chunks) is False
    confidence, warning = compute_confidence(chunks)
    assert confidence == "medium"
    assert warning is True


def test_confidence_only_refuses_very_low_scores(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "confidence_refuse_threshold", 0.12)
    chunks = [{"similarity_score": 0.08}]
    assert should_refuse_answer(chunks) is True


def test_chat_answers_with_medium_confidence_chunks(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "Methodology: mixed-methods research with surveys and computer vision analysis.",
    )

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Explain the methodology like I am a beginner"},
    )
    assert response.status_code == 200
    message = response.json()["message"]
    assert "could not find relevant information" not in message["content"].lower()
    assert message["citations"]
    assert message["confidence"] in {"high", "medium", "low"}


def test_semantic_search_returns_highlights_and_groups(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "Hospital report on patient outcomes and treatment methodology.",
        title="Hospital Report",
    )
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "News article about healthcare technology adoption in hospitals.",
        title="News Article",
    )

    response = client.post(
        "/api/v1/search/semantic",
        headers=auth_headers,
        json={"query": "hospital methodology", "project_id": project_id, "top_k": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["results"]
    assert payload["grouped_results"]
    assert payload["results"][0]["similarity_percent"] > 0
    assert payload["retrieval_ms"] is not None


def test_retrieval_inspect_endpoint(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "Guidelines for clinical research methodology and ethics.",
        title="Guidelines",
    )

    response = client.post(
        f"/api/v1/projects/{project_id}/retrieval/inspect",
        headers=auth_headers,
        json={"query": "methodology ethics", "top_k": 5, "simulate_llm": False},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["chunks_returned"] >= 1
    assert payload["embedding_preview"]
    assert payload["retrieval_ms"] >= 0
    assert payload["llm_context_preview"]


def test_match_highlights_extract_keywords():
    highlights = find_match_highlights(
        "methodology dataset results",
        "The methodology used a large dataset to produce results.",
    )
    assert "methodology" in highlights
    assert "dataset" in highlights


def test_group_results_by_document():
    results = [
        {
            "document_id": "a",
            "document_title": "Doc A",
            "similarity_score": 0.9,
            "chunk_text": "a",
            "chunk_index": 0,
        },
        {
            "document_id": "b",
            "document_title": "Doc B",
            "similarity_score": 0.8,
            "chunk_text": "b",
            "chunk_index": 0,
        },
        {
            "document_id": "a",
            "document_title": "Doc A",
            "similarity_score": 0.7,
            "chunk_text": "a2",
            "chunk_index": 1,
        },
    ]
    groups = group_results_by_document(results)
    assert len(groups) == 2
    assert groups[0]["chunk_count"] == 2
