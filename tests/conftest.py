from rdflib import Graph
import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.store.udc import UDC_SUMMARY_PATH


@pytest.fixture(scope="session")
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def ox_store():
    graph = Graph(store="Oxigraph")
    graph.parse(UDC_SUMMARY_PATH, format="ox-xml")
    yield graph
    graph.close()


@pytest.fixture(scope="session")
def memory_store():
    graph = Graph()
    graph.parse(UDC_SUMMARY_PATH, format="xml")
    yield graph
    graph.close()
