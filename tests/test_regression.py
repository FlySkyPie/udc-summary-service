import pytest

from tests.queries import (
    LIMIT_QUERIES,
    REPRESENTATIVE_FORMATS,
    REPRESENTATIVE_QUERIES,
    graph_result,
    result_row_set,
    normalize_json_bindings,
)


@pytest.mark.parametrize("name", sorted(REPRESENTATIVE_QUERIES))
def test_memory_and_oxigraph_results_match(ox_store, memory_store, name):
    query = REPRESENTATIVE_QUERIES[name]
    ox_result = ox_store.query(query)
    memory_result = memory_store.query(query)
    if ox_result.type == "ASK":
        assert ox_result.askAnswer == memory_result.askAnswer
    elif ox_result.type == "SELECT":
        ox_vars, ox_rows = result_row_set(ox_result)
        memory_vars, memory_rows = result_row_set(memory_result)
        assert ox_vars == memory_vars
        if name in LIMIT_QUERIES:
            assert len(ox_rows) == len(memory_rows)
        else:
            assert ox_rows == memory_rows
    else:
        assert graph_result(ox_result.graph) == graph_result(memory_result.graph)


@pytest.mark.parametrize("name", sorted(REPRESENTATIVE_QUERIES))
def test_http_results_match_backend(client, ox_store, name):
    query = REPRESENTATIVE_QUERIES[name]
    response = client.get("/sparql", params={"query": query})
    assert response.status_code == 200
    ox_result = ox_store.query(query)
    if ox_result.type == "ASK":
        assert response.json()["boolean"] is ox_result.askAnswer
    elif ox_result.type == "SELECT":
        _, expected_rows = result_row_set(ox_result)
        assert len(response.json()["results"]["bindings"]) == len(expected_rows)
    else:
        assert response.headers["content-type"].startswith("text/turtle")


@pytest.mark.parametrize("fmt", REPRESENTATIVE_FORMATS)
def test_select_formats(client, fmt):
    query = REPRESENTATIVE_QUERIES["en_labels_limit_10"]
    response = client.get("/sparql", params={"query": query, "format": fmt})
    assert response.status_code == 200
    assert response.content
    if fmt == "json":
        payload = response.json()
        assert len(payload["results"]["bindings"]) == 10
        assert len(normalize_json_bindings(payload)) == 10
    elif fmt == "csv":
        assert len(response.text.strip().splitlines()) == 11
    elif fmt == "tsv":
        assert len(response.text.strip().splitlines()) == 11


def test_graph_formats(client):
    query = REPRESENTATIVE_QUERIES["construct"]
    for fmt in ("turtle", "xml", "nt", "json-ld"):
        response = client.get("/sparql", params={"query": query, "format": fmt})
        assert response.status_code == 200
        assert response.content


def test_ask_rejects_csv_and_tsv(client):
    query = REPRESENTATIVE_QUERIES["ask"]
    for fmt in ("csv", "tsv"):
        response = client.get("/sparql", params={"query": query, "format": fmt})
        assert response.status_code == 406
    response = client.get("/sparql", params={"query": query, "format": "json"})
    assert response.status_code == 200
    assert response.json()["boolean"] is True
