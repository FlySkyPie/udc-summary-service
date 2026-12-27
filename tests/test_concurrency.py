from concurrent.futures import ThreadPoolExecutor

from rdflib import Literal, URIRef

from tests.queries import REPRESENTATIVE_QUERIES, result_row_set


def _json_row_set(response) -> frozenset:
    variables = response.json()["head"]["vars"]
    rows = set()
    for binding in response.json()["results"]["bindings"]:
        row = []
        for variable in variables:
            term = binding.get(variable)
            if term is None:
                row.append(None)
            elif term["type"] == "uri":
                row.append(URIRef(term["value"]))
            elif term["type"] == "literal":
                row.append(
                    Literal(
                        term["value"],
                        lang=term.get("xml:lang"),
                        datatype=URIRef(term["datatype"])
                        if term.get("datatype")
                        else None,
                    )
                )
            else:
                row.append(term["value"])
        rows.add(tuple(row))
    return frozenset(rows)


def test_concurrent_queries_are_consistent(client, ox_store):
    query = REPRESENTATIVE_QUERIES["all_en_labels"]
    _, expected_rows = result_row_set(ox_store.query(query))

    def run(_: int):
        response = client.get("/sparql", params={"query": query})
        assert response.status_code == 200
        return len(response.json()["results"]["bindings"]), _json_row_set(response)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))

    assert [count for count, _ in results] == [2460] * 8
    assert all(rows == expected_rows for _, rows in results)


def test_concurrent_optional_queries_are_consistent(client):
    query = REPRESENTATIVE_QUERIES["optional_scope_note"]

    def run(_: int):
        response = client.get("/sparql", params={"query": query})
        assert response.status_code == 200
        return len(response.json()["results"]["bindings"])

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    assert results == [6200] * 8


def test_concurrent_post_queries(client):
    query = REPRESENTATIVE_QUERIES["all_concepts"]

    def run(_: int):
        response = client.post(
            "/sparql",
            content=query,
            headers={"content-type": "application/sparql-query"},
        )
        assert response.status_code == 200
        return len(response.json()["results"]["bindings"])

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    assert results == [2460] * 8
