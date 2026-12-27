import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

import app.main as main
from tests.queries import REPRESENTATIVE_QUERIES


def test_healthz_stays_responsive_during_slow_query(monkeypatch):
    original = main._query_and_serialize

    def slow(store, query, accept, format_param):
        time.sleep(1.0)
        return original(store, query, accept, format_param)

    monkeypatch.setattr(main, "_query_and_serialize", slow)
    query = REPRESENTATIVE_QUERIES["all_en_labels"]

    with TestClient(main.app) as client:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(client.post, "/sparql", data={"query": query})
            time.sleep(0.2)
            started = time.perf_counter()
            health = client.get("/healthz")
            elapsed = time.perf_counter() - started
            response = future.result(timeout=10)

    assert health.status_code == 200
    assert elapsed < 0.5
    assert response.status_code == 200
