from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_repository_success():
    response = client.post(
        "/repository",
        json = {
            "repo_url": "https://github.com/torvalds/linux"
        }
    )

    assert response.status_code == 201
    assert response.json() == {
        "repo_url": "https://github.com/torvalds/linux",
        "owner": "torvalds",
        "repository": "linux",
    }

def test_create_repository_invalid_url():
    response = client.post(
        "/repository",
        json = {
            "repo_url": "invalid_url"
        }
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid repository URL"
    }
