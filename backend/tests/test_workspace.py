def _create_project(client, auth_headers, name="Workspace Project"):
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": name, "description": "Workspace test project"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _upload_document(client, auth_headers, project_id):
    import io

    response = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files={"file": ("workspace.txt", io.BytesIO(b"workspace content"), "text/plain")},
        data={"title": "Workspace Doc"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_workspace_notes_bookmarks_tags_and_dashboard(client, auth_headers):
    project_id = _create_project(client, auth_headers)
    document_id = _upload_document(client, auth_headers, project_id)

    note = client.post(
        "/api/v1/workspace/notes",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "document_id": document_id,
            "source_type": "document",
            "title": "Reading notes",
            "content": "- key point",
        },
    )
    assert note.status_code == 201
    note_id = note.json()["id"]

    note_update = client.patch(
        f"/api/v1/workspace/notes/{note_id}",
        headers=auth_headers,
        json={"content": "- updated point"},
    )
    assert note_update.status_code == 200
    assert note_update.json()["content"] == "- updated point"

    bookmark = client.post(
        "/api/v1/workspace/bookmarks",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "document_id": document_id,
            "target_type": "document",
            "target_id": document_id,
            "title": "Workspace Doc",
            "summary": "Important document",
        },
    )
    assert bookmark.status_code == 201

    tag = client.post(
        "/api/v1/workspace/tags",
        headers=auth_headers,
        json={"name": "Important"},
    )
    assert tag.status_code == 201
    tag_id = tag.json()["id"]

    assignment = client.post(
        "/api/v1/workspace/tag-assignments",
        headers=auth_headers,
        json={
            "tag_id": tag_id,
            "target_type": "document",
            "target_id": document_id,
            "project_id": project_id,
            "document_id": document_id,
        },
    )
    assert assignment.status_code == 201

    favorite = client.post(
        "/api/v1/workspace/favorites",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "target_type": "project",
            "target_id": project_id,
            "title": "Workspace Project",
        },
    )
    assert favorite.status_code == 201

    reading = client.patch(
        f"/api/v1/documents/{document_id}/reading-status",
        headers=auth_headers,
        json={"status": "reading", "progress_percent": 50},
    )
    assert reading.status_code == 200
    assert reading.json()["status"] == "reading"

    dashboard = client.get(f"/api/v1/projects/{project_id}/dashboard", headers=auth_headers)
    assert dashboard.status_code == 200
    data = dashboard.json()
    assert data["total_documents"] == 1
    assert data["notes_count"] >= 1
    assert data["bookmarks_count"] >= 1
    assert data["reading_in_progress"] >= 1


def test_workspace_search_and_exports(client, auth_headers):
    project_id = _create_project(client, auth_headers, name="Knowledge Project")

    note = client.post(
        "/api/v1/workspace/notes",
        headers=auth_headers,
        json={
            "project_id": project_id,
            "source_type": "project",
            "title": "Healthcare note",
            "content": "Study healthcare computer vision systems.",
        },
    )
    assert note.status_code == 201

    search = client.get(
        "/api/v1/workspace/search",
        headers=auth_headers,
        params={"q": "healthcare"},
    )
    assert search.status_code == 200
    assert any(item["entity_type"] == "note" for item in search.json()["results"])

    notes_export = client.get(f"/api/v1/projects/{project_id}/export/notes", headers=auth_headers)
    assert notes_export.status_code == 200
    assert "Healthcare note" in notes_export.text

    bookmarks_export = client.get("/api/v1/workspace/export/bookmarks", headers=auth_headers)
    assert bookmarks_export.status_code == 200

    metadata_export = client.get(
        f"/api/v1/projects/{project_id}/export/metadata",
        headers=auth_headers,
    )
    assert metadata_export.status_code == 200
    assert metadata_export.json()["project"]["id"] == project_id
