import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Chat Project"},
    )
    return response.json()["id"]


def _upload_and_process(
    client: TestClient,
    auth_headers: dict[str, str],
    db: Session,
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
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


def test_project_chat_answers_from_documents(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "methods.txt",
        "Methods Paper",
        "Methodology section describing the mixed-methods research methodology used in the study.",
    )

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert "methodology" in payload["message"]["content"].lower()
    assert payload["message"]["citations"]
    assert payload["message"]["citations"][0]["document_title"] == "Methods Paper"
    assert payload["message"]["citations"][0]["chunk_index"] >= 0
    assert payload["message"]["confidence"] in {"high", "medium", "low"}


def test_out_of_scope_question_returns_evidence_message(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "methods.txt",
        "Methods Paper",
        "Methodology section describing surveys only.",
    )

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Explain black hole physics and quantum entanglement theory"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "could not find relevant information" in payload["message"]["content"].lower()
    assert payload["message"]["low_confidence"] is True
    assert payload["message"]["confidence"] == "low"


def test_document_scoped_chat(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    doc_id = _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "results.txt",
        "Results Paper",
        "Results section with improved detection accuracy and lower false positives.",
    )

    response = client.post(
        f"/api/v1/chat/document/{doc_id}",
        headers=auth_headers,
        json={"message": "What were the results?", "project_id": project_id},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "results" in payload["message"]["content"].lower()
    assert payload["message"]["citations"][0]["document_title"] == "Results Paper"


def test_chat_history_persisted(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "notes.txt",
        "Notes",
        "Methodology notes about mixed-methods research methodology.",
    )

    first = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Summarize the methodology"},
    )
    session_id = first.json()["session_id"]

    second = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?", "session_id": session_id},
    )
    assert second.status_code == 200

    history = client.get(
        f"/api/v1/chat/history?session_id={session_id}",
        headers=auth_headers,
    )
    assert history.status_code == 200
    messages = history.json()["messages"]
    assert len(messages) >= 4
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_quick_action_key_findings(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "findings.txt",
        "Findings",
        "Key findings include improved accuracy and a strong methodology framework.",
    )

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "Show key findings", "action": "key_findings"},
    )
    assert response.status_code == 200
    assert response.json()["message"]["action"] == "key_findings"
