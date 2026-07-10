import io
from uuid import UUID

from sqlalchemy import select

from app.agent.types import AgentStatus, ResearchMode
from app.models.discovery import DiscoveryImport, DiscoveryImportStatus, DiscoverySearch
from app.models.research_agent import AgentSession
from app.models.research_report import ResearchReport
from app.models.user import User
from app.processing.pipeline import run_document_processing
from app.reports.types import CitationStyle, ReportStatus, ReportType, WritingStyle


def _create_project(client, auth_headers) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Analytics Project"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_and_process(client, auth_headers, db, project_id: str, title: str, content: str) -> str:
    upload = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": (f"{title}.txt", io.BytesIO(content.encode("utf-8")), "text/plain")},
        data={"title": title},
    )
    assert upload.status_code == 201
    document_id = upload.json()["id"]
    run_document_processing(document_id)
    db.expire_all()
    return document_id


def _seed_analytics_data(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    doc_one = _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "Methods Paper",
        "Methodology section describing the mixed-methods research methodology and data collection process.",
    )
    doc_two = _upload_and_process(
        client,
        auth_headers,
        db,
        project_id,
        "Results Paper",
        "Results section showing improved accuracy, lower false positives, and discussion of the dataset.",
    )

    user = db.scalar(select(User))
    assert user is not None

    first_chat = client.post(
        f"/api/v1/chat/project/{project_id}",
        headers=auth_headers,
        json={"message": "What methodology was used?"},
    )
    assert first_chat.status_code == 200, first_chat.text

    second_chat = client.post(
        f"/api/v1/chat/document/{doc_two}",
        headers=auth_headers,
        json={"message": "Summarize the results", "project_id": project_id},
    )
    assert second_chat.status_code == 200, second_chat.text

    client.patch(
        f"/api/v1/documents/{doc_one}/reading-status",
        headers=auth_headers,
        json={"status": "reading", "progress_percent": 45},
    )

    client.post(
        "/api/v1/workspace/notes",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "document_id": doc_one,
            "source_type": "document",
            "title": "Analytics note",
            "content": "Important method details.",
        },
    )

    search = DiscoverySearch(
        user_id=user.id,
        topic="coastal monitoring",
        query="coastal monitoring datasets",
        filters={"year": "2024"},
        results=[{"title": "Coastal Paper"}],
    )
    db.add(search)
    db.flush()

    db.add(
        DiscoveryImport(
            user_id=user.id,
            search_id=search.id,
            project_id=UUID(project_id),
            document_id=UUID(doc_one),
            external_id="paper-1",
            source="semantic-scholar",
            title="Imported Coastal Paper",
            status=DiscoveryImportStatus.completed,
        )
    )
    db.add(
        ResearchReport(
            user_id=user.id,
            project_id=UUID(project_id),
            report_type=ReportType.project_report,
            citation_style=CitationStyle.ieee,
            writing_style=WritingStyle.academic,
            title="Project Analytics Report",
            status=ReportStatus.completed,
            current_version_number=1,
        )
    )
    db.add(
        AgentSession(
            user_id=user.id,
            project_id=UUID(project_id),
            goal="Analyze project health",
            research_mode=ResearchMode.deep_research,
            status=AgentStatus.completed,
        )
    )
    db.commit()
    return project_id, doc_one, doc_two


def test_analytics_overview_and_project_health(client, auth_headers, db):
    project_id, _, _ = _seed_analytics_data(client, auth_headers, db)

    overview = client.get(
        "/api/v1/analytics/overview",
        headers=auth_headers,
        params={"project_id": project_id},
    )
    assert overview.status_code == 200, overview.text
    payload = overview.json()
    assert payload["total_ai_responses"] >= 2
    assert payload["total_tokens_used"] > 0
    assert payload["reports_generated"] >= 1
    assert payload["discovery_imports"] >= 1
    assert payload["daily_ai_usage"]
    assert payload["scoreboard"]

    project = client.get(
        f"/api/v1/analytics/project/{project_id}",
        headers=auth_headers,
    )
    assert project.status_code == 200, project.text
    project_payload = project.json()
    assert project_payload["health"]["score"] >= 0
    assert project_payload["health"]["documents_indexed"] >= 2
    assert "most_common_queries" in project_payload["search_analytics"]


def test_document_model_user_timeline_and_export_analytics(client, auth_headers, db):
    project_id, doc_one, _ = _seed_analytics_data(client, auth_headers, db)

    document = client.get(
        f"/api/v1/analytics/document/{project_id}",
        headers=auth_headers,
    )
    assert document.status_code == 200, document.text
    document_payload = document.json()
    assert len(document_payload["documents"]) >= 2
    assert any(item["document_id"] == doc_one for item in document_payload["documents"])

    model = client.get(
        "/api/v1/analytics/model",
        headers=auth_headers,
        params={"project_id": project_id},
    )
    assert model.status_code == 200, model.text
    model_payload = model.json()
    assert model_payload["models"]
    assert model_payload["provider_distribution"]

    user = client.get(
        "/api/v1/analytics/user",
        headers=auth_headers,
        params={"project_id": project_id},
    )
    assert user.status_code == 200, user.text
    user_payload = user.json()
    assert user_payload["insights"]["recent_activity"]

    timeline = client.get(
        "/api/v1/analytics/timeline",
        headers=auth_headers,
        params={"project_id": project_id, "limit": 20},
    )
    assert timeline.status_code == 200, timeline.text
    timeline_payload = timeline.json()
    assert timeline_payload["events"]

    export_json = client.get(
        f"/api/v1/analytics/project/{project_id}/export",
        headers=auth_headers,
        params={"format": "json"},
    )
    assert export_json.status_code == 200
    assert "overview" in export_json.text

    export_csv = client.get(
        f"/api/v1/analytics/project/{project_id}/export",
        headers=auth_headers,
        params={"format": "csv"},
    )
    assert export_csv.status_code == 200
    assert "document_title" in export_csv.text

    export_pdf = client.get(
        f"/api/v1/analytics/project/{project_id}/export",
        headers=auth_headers,
        params={"format": "pdf"},
    )
    assert export_pdf.status_code == 200
    assert export_pdf.headers["content-type"] == "application/pdf"
