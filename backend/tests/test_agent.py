import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Agent Project", "description": "Phase 10 agent tests"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_and_process(
    client: TestClient,
    auth_headers: dict[str, str],
    project_id: str,
    title: str,
    content: str,
    db: Session,
) -> str:
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": (f"{title}.txt", io.BytesIO(content.encode()), "text/plain")},
        data={"title": title},
    )
    assert upload.status_code == 201
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


PAPER_ONE = (
    "Research Paper: Coastal Monitoring\n"
    "Methodology: Mixed-methods using YOLO and field surveys.\n"
    "Dataset: 1,200 annotated coastal images.\n"
    "Results: Improved detection accuracy.\n"
    "Limitations: Limited geographic coverage.\n"
)

PAPER_TWO = (
    "Research Paper: Healthcare AI Diagnostics\n"
    "Methodology: Deep learning with Faster R-CNN on clinical scans.\n"
    "Dataset: 800 medical imaging samples.\n"
    "Results: High diagnostic sensitivity.\n"
    "Limitations: Single hospital dataset.\n"
)


def _setup_project(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    doc_one = _upload_and_process(client, auth_headers, project_id, "Coastal Paper", PAPER_ONE, db)
    doc_two = _upload_and_process(client, auth_headers, project_id, "Healthcare Paper", PAPER_TWO, db)
    return project_id, [doc_one, doc_two]


def test_agent_run_generates_plan_and_output(client, auth_headers, db):
    project_id, doc_ids = _setup_project(client, auth_headers, db)

    response = client.post(
        f"/api/v1/projects/{project_id}/agent/runs",
        headers=auth_headers,
        json={
            "goal": "Compare CNN and Vision Transformers for healthcare imaging.",
            "research_mode": "deep_research",
            "document_ids": doc_ids,
        },
    )
    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == "completed"
    assert payload["plan"]
    assert payload["steps"]
    assert payload["final_output"]
    assert payload["tools_used"]
    assert any(step["status"] in {"completed", "failed"} for step in payload["steps"])

    session_id = payload["id"]

    detail = client.get(f"/api/v1/agent/runs/{session_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["goal"].startswith("Compare CNN")

    listing = client.get(f"/api/v1/projects/{project_id}/agent/runs", headers=auth_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1


def test_agent_clear_memory(client, auth_headers, db):
    project_id, doc_ids = _setup_project(client, auth_headers, db)

    response = client.post(
        f"/api/v1/projects/{project_id}/agent/runs",
        headers=auth_headers,
        json={
            "goal": "Create a literature review for AI in healthcare.",
            "research_mode": "literature_review",
            "document_ids": doc_ids,
        },
    )
    assert response.status_code == 200
    session_id = response.json()["id"]
    assert response.json()["memory"]["previous_questions"]

    cleared = client.post(
        f"/api/v1/agent/runs/{session_id}/clear-memory",
        headers=auth_headers,
    )
    assert cleared.status_code == 200
    memory = cleared.json()["memory"]
    assert memory["previous_questions"] == []
    assert memory["recent_findings"] == []
