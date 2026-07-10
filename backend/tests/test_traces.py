import io

from sqlalchemy import select

from app.models.ai_trace import AIResponseTrace
from app.processing.pipeline import run_document_processing


def _create_project(client, auth_headers) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Trace Project"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_and_process(client, auth_headers, db, project_id: str) -> str:
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": ("trace.txt", io.BytesIO(b"Methodology and results for trace testing."), "text/plain")},
        data={"title": "Trace Paper"},
    )
    assert upload.status_code == 201
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


def test_chat_creates_trace_with_retrieval_chunks(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(client, auth_headers, db, project_id)

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()

    traces = db.scalars(select(AIResponseTrace)).all()
    assert len(traces) == 1
    trace = traces[0]
    assert trace.chat_message_id is not None
    assert trace.chat_session_id is not None
    assert trace.surface.value == "chat"
    assert trace.question == "What methodology was used?"
    assert trace.retrieval_ms is not None
    assert trace.total_ms is not None
    assert trace.input_tokens is not None
    assert trace.output_tokens is not None
    assert trace.total_tokens is not None
    assert trace.estimated_cost_usd is not None
    assert len(trace.retrieval_chunks) >= 1
    assert trace.retrieval_chunks[0].chunk_id is not None
    assert trace.retrieval_chunks[0].highlighted_passage
    assert trace.retrieval_chunks[0].used_in_prompt is True

    linked = client.get(
        f"/api/v1/chat/messages/{payload['message']['id']}/trace",
        headers=auth_headers,
    )
    assert linked.status_code == 200, linked.text
    linked_payload = linked.json()
    assert linked_payload["id"] == str(trace.id)
    assert linked_payload["retrieval_chunks"]
    assert linked_payload["retrieval_chunks"][0]["document_id"] is not None


def test_trace_endpoint_returns_trace_by_id(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(client, auth_headers, db, project_id)

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Summarize the document"},
    )
    assert response.status_code == 200

    trace = db.scalar(select(AIResponseTrace))
    assert trace is not None

    trace_response = client.get(
        f"/api/v1/traces/{trace.id}",
        headers=auth_headers,
    )
    assert trace_response.status_code == 200, trace_response.text
    payload = trace_response.json()
    assert payload["id"] == str(trace.id)
    assert payload["llm_provider"] == "fake"
    assert payload["llm_model"] == "fake-model"
    assert payload["embedding_model"]
    assert payload["citation_coverage_score"] is not None


def test_project_trace_overview_and_list_endpoints(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_and_process(client, auth_headers, db, project_id)

    response = client.post(
        f"/api/v1/chat/document/{document_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?", "project_id": project_id},
    )
    assert response.status_code == 200, response.text

    trace_list = client.get(
        f"/api/v1/projects/{project_id}/traces",
        headers=auth_headers,
    )
    assert trace_list.status_code == 200, trace_list.text
    trace_items = trace_list.json()
    assert len(trace_items) == 1
    assert trace_items[0]["chat_message_id"] == response.json()["message"]["id"]

    overview = client.get(
        f"/api/v1/projects/{project_id}/traces/overview",
        headers=auth_headers,
    )
    assert overview.status_code == 200, overview.text
    payload = overview.json()
    assert payload["trace_count"] == 1
    assert payload["latest_traces"]
    assert payload["confidence_history"]
    assert payload["most_cited_documents"]
    assert payload["most_cited_documents"][0]["document_id"] == document_id
