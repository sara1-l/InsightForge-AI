import io

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Report Project", "description": "Phase 9 report tests"},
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
)

PAPER_TWO = (
    "Research Paper: Healthcare AI Diagnostics\n"
    "Methodology: Deep learning with Faster R-CNN on clinical scans.\n"
    "Dataset: 800 medical imaging samples.\n"
    "Results: High diagnostic sensitivity.\n"
)


def _setup_project(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    _upload_and_process(client, auth_headers, project_id, "Coastal Paper", PAPER_ONE, db)
    _upload_and_process(client, auth_headers, project_id, "Healthcare Paper", PAPER_TWO, db)
    return project_id


def test_generate_literature_review_and_export(client, auth_headers, db):
    project_id = _setup_project(client, auth_headers, db)

    generate = client.post(
        f"/api/v1/projects/{project_id}/reports/generate",
        headers=auth_headers,
        json={
            "report_type": "literature_review",
            "citation_style": "ieee",
            "writing_style": "academic",
        },
    )
    assert generate.status_code == 200
    payload = generate.json()
    assert payload["status"] == "completed"
    assert payload["current_version"] is not None
    assert len(payload["current_version"]["content"]["sections"]) >= 10
    assert payload["current_version"]["content"]["references"]

    report_id = payload["id"]

    update = client.patch(
        f"/api/v1/reports/{report_id}",
        headers=auth_headers,
        json={
            "title": "Edited Literature Review",
            "sections": [
                {
                    "section_id": "introduction",
                    "title": "Introduction",
                    "content": "Edited introduction with synthesis across coastal and healthcare AI papers.",
                    "cited_documents": ["Coastal Paper"],
                }
            ],
        },
    )
    assert update.status_code == 200
    assert update.json()["title"] == "Edited Literature Review"

    for fmt in ("markdown", "html", "json", "docx", "pdf"):
        export = client.get(
            f"/api/v1/reports/{report_id}/export",
            headers=auth_headers,
            params={"format": fmt},
        )
        assert export.status_code == 200
        assert export.content

    versions = client.get(f"/api/v1/reports/{report_id}/versions", headers=auth_headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 1

    regenerate = client.post(
        f"/api/v1/reports/{report_id}/regenerate",
        headers=auth_headers,
        json={"writing_style": "technical"},
    )
    assert regenerate.status_code == 200
    assert regenerate.json()["current_version_number"] == 2

    listing = client.get(f"/api/v1/projects/{project_id}/reports", headers=auth_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1


def test_generate_comparison_report(client, auth_headers, db):
    project_id = _setup_project(client, auth_headers, db)
    docs = client.get(f"/api/v1/projects/{project_id}/documents", headers=auth_headers).json()["items"]
    doc_ids = [doc["id"] for doc in docs[:2]]

    response = client.post(
        f"/api/v1/projects/{project_id}/reports/generate",
        headers=auth_headers,
        json={
            "report_type": "comparison",
            "document_ids": doc_ids,
            "citation_style": "apa",
            "writing_style": "bullet_format",
        },
    )
    assert response.status_code == 200
    sections = response.json()["current_version"]["content"]["sections"]
    assert any(section["section_id"] == "methodology_table" for section in sections)
