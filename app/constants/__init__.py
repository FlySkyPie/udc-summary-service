__all__ = [
    "MAX_QUERY_LENGTH",
    "MAX_RESULT_ROWS",
    "QUERY_TIMEOUT_SECONDS",
    "MAX_CONCURRENT_QUERIES",
    "SELECT_FORMATS",
    "GRAPH_FORMATS",
    "DEFAULT_SELECT_FORMAT",
    "DEFAULT_GRAPH_FORMAT",
]

MAX_QUERY_LENGTH = 64 * 1024
MAX_RESULT_ROWS = 50_000
QUERY_TIMEOUT_SECONDS = 30.0
MAX_CONCURRENT_QUERIES = 8

SELECT_FORMATS: dict[str, tuple[str, str]] = {
    "json": ("json", "application/sparql-results+json"),
    "application/sparql-results+json": ("json", "application/sparql-results+json"),
    "xml": ("xml", "application/sparql-results+xml"),
    "application/sparql-results+xml": ("xml", "application/sparql-results+xml"),
    "csv": ("csv", "text/csv"),
    "text/csv": ("csv", "text/csv"),
    "tsv": ("tsv", "text/tab-separated-values"),
    "text/tab-separated-values": ("tsv", "text/tab-separated-values"),
}

GRAPH_FORMATS: dict[str, tuple[str, str]] = {
    "turtle": ("turtle", "text/turtle"),
    "text/turtle": ("turtle", "text/turtle"),
    "rdfxml": ("xml", "application/rdf+xml"),
    "xml": ("xml", "application/rdf+xml"),
    "application/rdf+xml": ("xml", "application/rdf+xml"),
    "nt": ("nt", "application/n-triples"),
    "ntriples": ("nt", "application/n-triples"),
    "application/n-triples": ("nt", "application/n-triples"),
    "json-ld": ("json-ld", "application/ld+json"),
    "jsonld": ("json-ld", "application/ld+json"),
    "application/ld+json": ("json-ld", "application/ld+json"),
}

DEFAULT_SELECT_FORMAT = (
    "json",
    "application/sparql-results+json",
)
DEFAULT_GRAPH_FORMAT = (
    "turtle",
    "text/turtle",
)
