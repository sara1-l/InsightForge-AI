import io

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_knowledge import DocumentKnowledge, KnowledgeStatus
from app.processing.pipeline import run_document_processing


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Knowledge Project"},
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


def _process_document(db: Session, document_id: str) -> Document:
    run_document_processing(document_id)
    db.expire_all()
    document = db.get(Document, document_id)
    assert document is not None
    return document


RESEARCH_PAPER = (
    "Abstract\n"
    "This study evaluates coastal monitoring systems.\n\n"
    "Methodology\n"
    "We applied a mixed-methods research methodology using field surveys and computer vision.\n"
    "The dataset included 1,200 annotated images collected over six months.\n\n"
    "Results\n"
    "The results show improved detection accuracy and lower false positives.\n"
)

BUSINESS_REPORT = (
    "Business Report Q4\n"
    "Annual revenue reached $12M with 18% year-over-year growth.\n"
    "Key risks include supply chain disruption and regulatory changes.\n"
)

TECH_DOCS = (
    "Technical Documentation\n"
    "The platform uses a microservices architecture behind an API gateway.\n"
    "Components include auth service, document service, and search service.\n"
    "Workflow: Client -> Gateway -> Service -> Database.\n"
)

STUDY_NOTES = (
    "Study Notes: Biology\n"
    "Photosynthesis converts light energy into chemical energy.\n"
    "Chlorophyll absorbs light. ATP stores energy for cellular processes.\n"
)


def test_pipeline_extracts_research_paper_knowledge(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "paper.txt", "Research Paper", RESEARCH_PAPER
    )
    _process_document(db, document_id)

    record = db.scalar(
        select(DocumentKnowledge).where(DocumentKnowledge.document_id == document_id)
    )
    assert record is not None
    assert record.status == KnowledgeStatus.completed
    assert record.knowledge_data is not None
    assert record.knowledge_data["document_type"] == "research_paper"
    assert record.knowledge_data["methodology"]
    assert record.knowledge_data["dataset_used"]

    response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights",
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["knowledge"]["document_type"] == "research_paper"


def test_business_report_type_specific_fields(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "report.txt", "Business Report", BUSINESS_REPORT
    )
    _process_document(db, document_id)

    response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights",
        headers=auth_headers,
    )
    knowledge = response.json()["knowledge"]
    assert knowledge["document_type"] == "business_report"
    assert knowledge["type_specific"]["revenue"]
    assert knowledge["type_specific"]["growth"]
    assert knowledge["type_specific"]["risks"]


def test_technical_documentation_type_specific_fields(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "docs.txt", "Tech Docs", TECH_DOCS
    )
    _process_document(db, document_id)

    response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights",
        headers=auth_headers,
    )
    knowledge = response.json()["knowledge"]
    assert knowledge["document_type"] == "technical_documentation"
    assert knowledge["type_specific"]["architecture"]
    assert knowledge["type_specific"]["components"]


def test_study_notes_type_specific_fields(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "notes.txt", "Study Notes", STUDY_NOTES
    )
    _process_document(db, document_id)

    response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights",
        headers=auth_headers,
    )
    knowledge = response.json()["knowledge"]
    assert knowledge["document_type"] == "study_notes"
    assert knowledge["type_specific"]["topics"]
    assert knowledge["type_specific"]["definitions"]


def test_insight_action_returns_grounded_response(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "paper.txt", "Research Paper", RESEARCH_PAPER
    )
    _process_document(db, document_id)

    response = client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights/action",
        headers=auth_headers,
        json={"action": "technical_summary"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["action"] == "technical_summary"
    assert payload["content"]
    assert payload["confidence"] in {"high", "medium", "low"}
    assert isinstance(payload["citations"], list)


def test_regenerate_insights(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_text_document(
        client, auth_headers, project_id, "paper.txt", "Research Paper", RESEARCH_PAPER
    )
    _process_document(db, document_id)

    response = client.post(
        f"/api/v1/projects/{project_id}/documents/{document_id}/insights/regenerate",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
