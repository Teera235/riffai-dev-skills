from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_get_plot():
    assert client.get("/plots/1").json()["crop"] == "rice"


def test_missing_plot():
    assert client.get("/plots/99").status_code == 404
