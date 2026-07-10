import io

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Retrieval Project"},
    )
    return response.json()["id"]


def _upload_text_document(
    client: TestClient,
    auth_headers: dict[str, str],
    project_id: str,
    filename: str,
    title: str,
    content: str,
) -> str:
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": (filename, io.BytesIO(content.encode("utf-8")), "text/plain")},
        data={"title": title},
    )
    assert upload.status_code == 201
    return upload.json()["id"]


def _upload_research_paper(client: TestClient, auth_headers: dict[str, str], project_id: str) -> str:
    paper_text = (
        "Abstract\n"
        "This study evaluates coastal monitoring systems.\n\n"
        "Methodology\n"
        "We applied a mixed-methods research methodology using field surveys and computer vision.\n"
        "The dataset included 1,200 annotated images collected over six months.\n\n"
        "Results\n"
        "The results show improved detection accuracy and lower false positives.\n"
        "Discussion\n"
        "These results suggest the dataset quality was the primary driver of performance.\n"
    )
    return _upload_text_document(
        client, auth_headers, project_id, "paper.txt", "Research Paper", paper_text
    )


def _process_document(db: Session, document_id: str) -> Document:
    run_document_processing(document_id)
    db.expire_all()
    document = db.get(Document, document_id)
    assert document is not None
    return document


def test_pipeline_indexes_chunks(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_research_paper(client, auth_headers, project_id)

    document = _process_document(db, document_id)
    assert document.status.value == "completed"

    chunk_count = db.scalar(
        select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )
    assert chunk_count and chunk_count > 0


def test_semantic_search_returns_relevant_chunks(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_research_paper(client, auth_headers, project_id)
    _process_document(db, document_id)

    for query, expected_term in [
        ("methodology", "methodology"),
        ("results", "results"),
        ("dataset", "dataset"),
    ]:
        response = client.post(
            "/api/v1/search/semantic",
            headers=auth_headers,
            json={"query": query, "project_id": project_id, "top_k": 5},
        )
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["query"] == query
        assert payload["results"], f"No results for query '{query}'"
        top_result = payload["results"][0]
        assert expected_term in top_result["chunk_text"].lower()
        assert top_result["document_id"] == document_id
        assert top_result["similarity_score"] > 0


def test_reindex_regenerates_chunks(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_research_paper(client, auth_headers, project_id)
    _process_document(db, document_id)

    initial_count = db.scalar(
        select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )

    response = client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/reindex",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["chunk_count"] == initial_count

    final_count = db.scalar(
        select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )
    assert final_count == initial_count


def test_retrieval_stats_report_chunk_and_embedding_counts(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_research_paper(client, auth_headers, project_id)
    _process_document(db, document_id)

    response = client.get(
        f"/api/v1/projects/{project_id}/retrieval/stats",
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_chunks"] > 0
    assert payload["total_embeddings"] == payload["total_chunks"]
    assert payload["indexed_document_count"] == 1
    assert payload["documents"][0]["chunk_count"] == payload["total_chunks"]
    assert payload["documents"][0]["embedding_count"] == payload["total_chunks"]


def test_semantic_search_spans_all_project_documents(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)

    doc_one = _upload_text_document(
        client,
        auth_headers,
        project_id,
        "methods.txt",
        "Methods Paper",
        "Methodology section describing the experimental methodology and survey design used.",
    )
    doc_two = _upload_text_document(
        client,
        auth_headers,
        project_id,
        "results.txt",
        "Results Paper",
        "Results section summarizing key results and performance outcomes from the evaluation.",
    )
    _process_document(db, doc_one)
    _process_document(db, doc_two)

    stats = client.get(
        f"/api/v1/projects/{project_id}/retrieval/stats",
        headers=auth_headers,
    ).json()
    assert stats["indexed_document_count"] == 2
    assert stats["total_chunks"] == stats["documents"][0]["chunk_count"] + stats["documents"][1]["chunk_count"]

    response = client.post(
        "/api/v1/search/semantic",
        headers=auth_headers,
        json={"query": "research findings", "project_id": project_id, "top_k": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["searched_document_count"] == 2
    assert payload["matched_document_count"] >= 1
    document_ids = {item["document_id"] for item in payload["results"]}
    assert doc_one in document_ids or doc_two in document_ids
    assert all(item["document_title"] for item in payload["results"])
    assert all(item["similarity_score"] >= 0 for item in payload["results"])


def test_project_chunks_overview_includes_embeddings(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_research_paper(client, auth_headers, project_id)
    _process_document(db, document_id)

    response = client.get(
        f"/api/v1/projects/{project_id}/retrieval/chunks",
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_chunks"] > 0
    assert payload["total_embeddings"] == payload["total_chunks"]
    assert payload["chunks"][0]["embedding_dimension"] == 384
    assert len(payload["chunks"][0]["embedding_preview"]) == 8
