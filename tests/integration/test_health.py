import pytest

pytestmark = pytest.mark.integration


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "emsi-assistant"}


def test_root_endpoint_reports_application_status(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"
    assert response.json()["version"]


def test_openapi_exposes_main_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for expected in ("/auth/login", "/auth/register", "/chat/ask", "/documents/upload", "/admin/users"):
        assert expected in paths
