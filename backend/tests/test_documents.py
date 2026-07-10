import io

def _create_project(client, auth_headers):
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Doc Project"},
    )
    return response.json()["id"]


def test_upload_list_download_delete_document(client, auth_headers):
    project_id = _create_project(client, auth_headers)
    file_content = b"Hello InsightForge"
    files = {"file": ("notes.txt", io.BytesIO(file_content), "text/plain")}

    upload_response = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files=files,
        data={"title": "My Notes"},
    )
    assert upload_response.status_code == 201
    document = upload_response.json()
    assert document["title"] == "My Notes"
    assert document["status"] == "pending"
    assert "trust_badges" in document

    list_response = client.get(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
    )
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert "trust_badges" in list_response.json()["items"][0]

    download_response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document['id']}/download",
        headers=auth_headers,
    )
    assert download_response.status_code == 200
    assert download_response.content == file_content

    delete_response = client.delete(
        f"/api/v1/projects/{project_id}/documents/{document['id']}",
        headers=auth_headers,
    )
    assert delete_response.status_code == 204


def test_reject_unsupported_file_type(client, auth_headers):
    project_id = _create_project(client, auth_headers)
    files = {"file": ("bad.exe", io.BytesIO(b"binary"), "application/octet-stream")}

    response = client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files=files,
    )
    assert response.status_code == 400


def test_document_ownership(client, auth_headers):
    project_id = _create_project(client, auth_headers)

    other_register = client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "securepass123"},
    )
    assert other_register.status_code == 201
    other_login = client.post(
        "/api/v1/auth/login",
        json={"email": "other@example.com", "password": "securepass123"},
    )
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}

    response = client.get(
        f"/api/v1/projects/{project_id}/documents",
        headers=other_headers,
    )
    assert response.status_code == 403
