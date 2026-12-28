import pytest

from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "workspace_path", tmp_path)

    with TestClient(
        main.app,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 12345),
    ) as test_client:
        yield test_client


def test_home_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_api_status(client):
    response = client.get("/api/status")

    assert response.status_code == 200


def test_list_files_without_workspace(client, monkeypatch):
    monkeypatch.setattr(main, "workspace_path", None)

    response = client.post(
        "/api/files/list",
        json={"path": ""},
    )

    assert response.status_code in (400, 403, 409)


def test_list_files_with_workspace(client):
    response = client.post(
        "/api/files/list",
        json={"path": ""},
    )

    assert response.status_code == 200


def test_write_and_read_file(client):
    write_response = client.post(
        "/api/files/write",
        json={
            "path": "api_test.txt",
            "content": "MiniDev API test",
        },
    )

    assert write_response.status_code == 200

    read_response = client.post(
        "/api/files/read",
        json={"path": "api_test.txt"},
    )

    assert read_response.status_code == 200
    assert "MiniDev API test" in read_response.text


def test_delete_file(client):
    client.post(
        "/api/files/write",
        json={
            "path": "delete_me.txt",
            "content": "temporary",
        },
    )

    response = client.post(
        "/api/files/delete",
        json={"path": "delete_me.txt"},
    )

    assert response.status_code == 200


def test_api_rejects_path_traversal(client):
    response = client.post(
        "/api/files/read",
        json={"path": "../outside.txt"},
    )

    assert response.status_code in (400, 403)


def test_api_rejects_absolute_path(client):
    response = client.post(
        "/api/files/read",
        json={"path": "/etc/passwd"},
    )

    assert response.status_code in (400, 403)
