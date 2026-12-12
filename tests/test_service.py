import pytest
from fastapi.testclient import TestClient

from material.main import app, slots


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_sample_evaluate_predict(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/benchmark").json()["holdout_mae_mpa"] < 7
    samples = client.get("/api/sample").json()
    response = client.post("/api/predict", json={"mixes": [item["mix"] for item in samples]})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()["predictions"]) == 3


def test_file_and_validation(client):
    assert len(client.get("/api/dataset.csv").text.splitlines()) == 1031
    assert client.post("/api/predict", content=b"x" * 4097).status_code == 413
    assert client.post("/api/predict", json={"mixes": []}).status_code == 422
    mix = client.get("/api/sample").json()[0]["mix"]
    assert client.post("/api/predict", json={"mixes": [{**mix, "cement": 0}]}).status_code == 422
    assert client.post("/api/predict", json={"mixes": [mix] * 5}).status_code == 422


def test_source_grounding(client):
    entries = client.get("/api/references", params={"q": "curing hydration"}).json()["results"]
    assert entries[0]["source"] == "Federal Highway Administration"
    assert "curing" in entries[0]["title"].lower()
    assert entries[0]["url"].startswith("https://")
    assert client.get("/api/references", params={"q": "ptolemaic astrology"}).json() == {"results": []}


def test_busy_prediction(client):
    mix = client.get("/api/sample").json()[0]["mix"]
    assert slots.acquire(blocking=False)
    assert slots.acquire(blocking=False)
    try:
        assert client.post("/api/predict", json={"mixes": [mix]}).status_code == 503
    finally:
        slots.release()
        slots.release()
