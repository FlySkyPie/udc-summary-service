from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from rdflib import Graph

__all__ = ["UdcStore"]

UDC_SUMMARY_PATH = Path(__file__).resolve().parents[2] / "data" / "udcsummary-skos.rdf"


def get_udc_store() -> Iterator[Graph]:
    graph = Graph(store="Oxigraph")
    graph.parse(UDC_SUMMARY_PATH, format="ox-xml")
    try:
        yield graph
    finally:
        graph.close()


UdcStore = Annotated[Graph, Depends(get_udc_store, scope="lifespan")]
