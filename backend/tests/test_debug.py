import io

from app.processing.pipeline import run_document_processing


def _create_project(client, auth_headers) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Debug Project"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_and_process(client, auth_headers, db, project_id: str) -> str:
    content = (
        "Methodology section describing the mixed-methods research methodology and data collection process. "
        "Results section showing improved accuracy and lower false positives."
    )
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": ("debug.txt", io.BytesIO(content.encode("utf-8")), "text/plain")},
        data={"title": "Debug Paper"},
    )
    assert upload.status_code == 201
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


def test_trace_debug_endpoint_returns_pipeline_and_timeline(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(client, auth_headers, db, project_id)

    chat = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?"},
    )
    assert chat.status_code == 200, chat.text
    message_id = chat.json()["message"]["id"]

    debug = client.get(f"/api/v1/debug/messages/{message_id}", headers=auth_headers)
    assert debug.status_code == 200, debug.text
    payload = debug.json()
    assert payload["trace"]["chat_message_id"] == message_id
    assert len(payload["pipeline"]) >= 5
    assert payload["timeline"]
    assert payload["prompt_inspector"]["chunk_count"] >= 0
    assert payload["performance"]["total_ms"] is not None
    assert payload["model_observability"]["model"]


def test_project_debug_overview_sessions_and_exports(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(client, auth_headers, db, project_id)

    chat = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Summarize the results"},
    )
    assert chat.status_code == 200, chat.text
    trace_id = client.get(
        f"/api/v1/chat/messages/{chat.json()['message']['id']}/trace",
        headers=auth_headers,
    ).json()["id"]

    overview = client.get(f"/api/v1/debug/projects/{project_id}/overview", headers=auth_headers)
    assert overview.status_code == 200
    assert overview.json()["trace_count"] >= 1

    sessions = client.get(f"/api/v1/debug/projects/{project_id}/sessions", headers=auth_headers)
    assert sessions.status_code == 200
    assert sessions.json()

    errors = client.get(f"/api/v1/debug/projects/{project_id}/errors", headers=auth_headers)
    assert errors.status_code == 200

    export_json = client.get(
        f"/api/v1/debug/traces/{trace_id}/export",
        headers=auth_headers,
        params={"format": "json"},
    )
    assert export_json.status_code == 200
    assert "pipeline" in export_json.text

    export_csv = client.get(
        f"/api/v1/debug/traces/{trace_id}/export",
        headers=auth_headers,
        params={"format": "csv"},
    )
    assert export_csv.status_code == 200
    assert "pipeline" in export_csv.text
