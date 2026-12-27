from concurrent.futures import ThreadPoolExecutor
import threading

from fastapi.testclient import TestClient

import app.constants as constants
import app.main as main
from tests.queries import REPRESENTATIVE_QUERIES


def test_invalid_query_returns_400(client):
    response = client.get("/sparql", params={"query": "SELECT ?s WHERE { ?s ?p }"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == 400


def test_unknown_prefix_returns_400(client):
    response = client.get(
        "/sparql", params={"query": "SELECT ?s WHERE { ?s unknown:pred ?o }"}
    )
    assert response.status_code == 400


def test_service_clause_rejected(client):
    for query in (
        "SELECT * WHERE { SERVICE <http://example.org/sparql> { ?s ?p ?o } }",
        "SELECT * WHERE { ?s ?p ?o . SERVICE SILENT <http://example.org/sparql> { ?s ?p ?o } }",
    ):
        response = client.get("/sparql", params={"query": query})
        assert response.status_code == 400
        assert "SERVICE" in response.json()["error"]["message"]


def test_service_text_in_literal_allowed(client):
    query = (
        'SELECT ?s WHERE { ?s ?p ?o . FILTER(?o = "SERVICE <http://x>") } LIMIT 1'
    )
    response = client.get("/sparql", params={"query": query})
    assert response.status_code == 200


def test_query_too_long_returns_413(client):
    query = "SELECT * WHERE { ?s ?p ?o } LIMIT 1" + " " * constants.MAX_QUERY_LENGTH
    response = client.post(
        "/sparql",
        content=query.encode("utf-8"),
        headers={"content-type": "application/sparql-query"},
    )
    assert response.status_code == 413


def test_result_row_limit(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_RESULT_ROWS", 5)
    response = client.get(
        "/sparql", params={"query": REPRESENTATIVE_QUERIES["all_en_labels"]}
    )
    assert response.status_code == 413
    assert "5 rows" in response.json()["error"]["message"]


def test_construct_triple_limit(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_RESULT_ROWS", 5)
    response = client.get(
        "/sparql", params={"query": REPRESENTATIVE_QUERIES["construct"]}
    )
    assert response.status_code == 413
    assert "5 triples" in response.json()["error"]["message"]


def test_query_timeout_returns_504(client, monkeypatch):
    monkeypatch.setattr(main, "QUERY_TIMEOUT_SECONDS", 0.0001)
    response = client.get(
        "/sparql", params={"query": REPRESENTATIVE_QUERIES["all_en_labels"]}
    )
    assert response.status_code == 504


def test_unsupported_format_returns_406(client):
    response = client.get(
        "/sparql",
        params={"query": REPRESENTATIVE_QUERIES["ask"], "format": "nope"},
    )
    assert response.status_code == 406
    response = client.get(
        "/sparql",
        params={"query": REPRESENTATIVE_QUERIES["construct"], "format": "nope"},
    )
    assert response.status_code == 406


def test_post_unsupported_media_type_returns_415(client):
    response = client.post(
        "/sparql",
        content="SELECT * WHERE { ?s ?p ?o } LIMIT 1",
        headers={"content-type": "text/plain"},
    )
    assert response.status_code == 415


def test_post_missing_query_returns_400(client):
    response = client.post("/sparql", data={})
    assert response.status_code == 400


def test_post_form_and_body_query(client):
    query = "SELECT ?s WHERE { ?s ?p ?o } LIMIT 1"
    form_response = client.post("/sparql", data={"query": query})
    assert form_response.status_code == 200
    body_response = client.post(
        "/sparql", content=query, headers={"content-type": "application/sparql-query"}
    )
    assert body_response.status_code == 200
    assert form_response.json() == body_response.json()


def test_update_rejected(client):
    response = client.get(
        "/sparql", params={"query": "INSERT DATA { <http://a> <http://b> <http://c> }"}
    )
    assert response.status_code == 400


def test_concurrency_limit_returns_503(monkeypatch):
    original = main._query_and_serialize
    release = threading.Event()
    entered = threading.Event()

    def blocking(store, query, accept, format_param):
        entered.set()
        release.wait(timeout=5)
        return original(store, query, accept, format_param)

    monkeypatch.setattr(main, "_query_and_serialize", blocking)
    monkeypatch.setattr(main, "_QUERY_SEMAPHORE", threading.BoundedSemaphore(1))

    with TestClient(main.app) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(
                client.get,
                "/sparql",
                params={"query": "SELECT ?s WHERE { ?s ?p ?o } LIMIT 1"},
            )
            assert entered.wait(timeout=5)
            second = client.get(
                "/sparql",
                params={"query": "SELECT ?s WHERE { ?s ?p ?o } LIMIT 2"},
            )
            release.set()
            first_result = first.result(timeout=10)
        assert second.status_code == 503
        assert first_result.status_code == 200
