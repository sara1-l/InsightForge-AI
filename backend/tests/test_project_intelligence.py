import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str], name: str = "AI Healthcare") -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": name, "description": "Multi-document research project"},
    )
    return response.json()["id"]


def _upload_text(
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


def _process(client: TestClient, auth_headers: dict[str, str], project_id: str, document_id: str, db: Session):
    run_document_processing(document_id)
    db.expire_all()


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

BUSINESS_REPORT = (
    "Business Report\n"
    "Annual revenue reached $12M with 18% growth.\n"
    "Key risks include regulatory changes.\n"
)


def _setup_project_with_docs(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    doc_one = _upload_text(client, auth_headers, project_id, "paper1.txt", "Coastal Paper", PAPER_ONE)
    doc_two = _upload_text(client, auth_headers, project_id, "paper2.txt", "Healthcare Paper", PAPER_TWO)
    doc_three = _upload_text(client, auth_headers, project_id, "report.txt", "Business Report", BUSINESS_REPORT)
    for doc_id in (doc_one, doc_two, doc_three):
        _process(client, auth_headers, project_id, doc_id, db)
    return project_id, [doc_one, doc_two, doc_three]


def test_project_intelligence_analyze(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)

    response = client.post(
        f"/api/v1/projects/{project_id}/intelligence/analyze",
        headers=auth_headers,
        json={"force": True},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["snapshot"]["document_count"] == 3
    assert payload["snapshot"]["synthesis"]["executive_summary"]
    assert payload["snapshot"]["trends"]["algorithms"]
    assert payload["snapshot"]["gaps"]["missing_topics"]


def test_compare_documents(client, auth_headers, db):
    project_id, doc_ids = _setup_project_with_docs(client, auth_headers, db)

    response = client.post(
        f"/api/v1/projects/{project_id}/intelligence/compare",
        headers=auth_headers,
        json={"document_ids": doc_ids[:2]},
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["documents"]) == 2
    assert len(payload["rows"]) >= 5
    assert any(row["field"] == "Methodology" for row in payload["rows"])


def test_trends_endpoint(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)
    client.post(
        f"/api/v1/projects/{project_id}/intelligence/analyze",
        headers=auth_headers,
        json={"force": True},
    )

    response = client.get(
        f"/api/v1/projects/{project_id}/intelligence/trends",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert "common_topics" in response.json()


def test_gaps_and_recommendations(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)
    client.post(
        f"/api/v1/projects/{project_id}/intelligence/analyze",
        headers=auth_headers,
        json={"force": True},
    )

    gaps = client.get(
        f"/api/v1/projects/{project_id}/intelligence/gaps",
        headers=auth_headers,
    )
    assert gaps.status_code == 200
    assert gaps.json()["missing_topics"]

    recs = client.get(
        f"/api/v1/projects/{project_id}/intelligence/recommendations",
        headers=auth_headers,
    )
    assert recs.status_code == 200
    assert recs.json()["future_research_directions"]


def test_cross_document_chat_cites_multiple_docs(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)

    response = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodologies are used across these documents?"},
    )
    assert response.status_code == 200
    message = response.json()["message"]
    assert message["content"]
    assert len(message["citations"]) >= 1
    assert message["citations"][0]["document_title"]


def test_export_report_docx(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)
    client.post(
        f"/api/v1/projects/{project_id}/intelligence/analyze",
        headers=auth_headers,
        json={"force": True},
    )

    response = client.get(
        f"/api/v1/projects/{project_id}/intelligence/export?format=docx",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert "wordprocessingml" in response.headers["content-type"]
    assert len(response.content) > 100


def test_export_report_pdf(client, auth_headers, db):
    project_id, _ = _setup_project_with_docs(client, auth_headers, db)
    client.post(
        f"/api/v1/projects/{project_id}/intelligence/analyze",
        headers=auth_headers,
        json={"force": True},
    )

    response = client.get(
        f"/api/v1/projects/{project_id}/intelligence/export?format=pdf",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert len(response.content) > 2000
