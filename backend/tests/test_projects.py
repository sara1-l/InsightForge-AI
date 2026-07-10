def test_create_and_list_projects(client, auth_headers):
    create_response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Test Project", "description": "A test project"},
    )
    assert create_response.status_code == 201
    project = create_response.json()
    assert project["name"] == "Test Project"

    list_response = client.get("/api/v1/projects", headers=auth_headers)
    assert list_response.status_code == 200
    data = list_response.json()
    assert data["total"] >= 1
    assert any(item["id"] == project["id"] for item in data["items"])


def test_get_update_delete_project(client, auth_headers):
    create_response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Lifecycle Project"},
    )
    project_id = create_response.json()["id"]

    get_response = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_response.status_code == 200

    update_response = client.patch(
        f"/api/v1/projects/{project_id}",
        headers=auth_headers,
        json={"name": "Updated Project", "status": "archived"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Project"
    assert update_response.json()["status"] == "archived"

    delete_response = client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert delete_response.status_code == 204

    missing_response = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert missing_response.status_code == 404


def test_project_requires_auth(client):
    response = client.get("/api/v1/projects")
    assert response.status_code == 401
