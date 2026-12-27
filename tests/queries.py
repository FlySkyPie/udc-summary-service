from rdflib import Literal, URIRef
from rdflib.namespace import XSD

REPRESENTATIVE_QUERIES: dict[str, str] = {
    "en_labels_limit_10": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        'SELECT ?s ?l WHERE { ?s skos:prefLabel ?l . FILTER(LANG(?l) = "en") } '
        "LIMIT 10"
    ),
    "all_en_labels": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        'SELECT ?s ?l WHERE { ?s skos:prefLabel ?l . FILTER(LANG(?l) = "en") }'
    ),
    "all_concepts": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "SELECT ?s WHERE { ?s a skos:Concept }"
    ),
    "broader_path": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "SELECT ?child WHERE { ?child skos:broader+ <http://udcdata.info/078885> }"
    ),
    "group_by_lang": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "SELECT ?lang (COUNT(?l) AS ?c) WHERE { ?s skos:prefLabel ?l } "
        "GROUP BY (LANG(?l) AS ?lang)"
    ),
    "optional_scope_note": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "SELECT ?s ?l ?n WHERE { ?s a skos:Concept . ?s skos:prefLabel ?l . "
        'FILTER(LANG(?l) = "en") OPTIONAL { ?s skos:scopeNote ?n } }'
    ),
    "three_way_join": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "SELECT ?s ?l ?n WHERE { ?s a skos:Concept . ?s skos:prefLabel ?l . "
        'FILTER(LANG(?l) = "en") ?s skos:scopeNote ?n }'
    ),
    "ask": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "ASK { ?s skos:prefLabel ?l }"
    ),
    "construct": (
        "PREFIX skos: <http://www.w3.org/2004/02/skos/core#> "
        "CONSTRUCT { ?s skos:prefLabel ?l } WHERE { ?s skos:prefLabel ?l . "
        'FILTER(LANG(?l) = "en") }'
    ),
    "describe": "DESCRIBE <http://udcdata.info/000002>",
    "pattern_with_graph_prefix": "SELECT ?s WHERE { ?s skos:prefLabel ?l } LIMIT 1",
}

LIMIT_QUERIES = frozenset(
    {
        "en_labels_limit_10",
        "pattern_with_graph_prefix",
    }
)

REPRESENTATIVE_FORMATS = ("json", "xml", "csv", "tsv")


def normalize_term(term):
    if isinstance(term, Literal) and term.datatype == XSD.string:
        return Literal(str(term), lang=term.language)
    return term


def result_row_set(result) -> tuple[list[str], frozenset]:
    variables = list(result.vars or [])
    rows = frozenset(
        tuple(normalize_term(row.get(variable)) for variable in variables)
        for row in result.bindings
    )
    return [str(v) for v in variables], rows


def graph_result(graph) -> frozenset:
    return frozenset(
        tuple(normalize_term(term) for term in triple) for triple in graph
    )


def normalize_json_bindings(payload: dict) -> frozenset:
    rows = set()
    for binding in payload["results"]["bindings"]:
        row = []
        for key in sorted(binding):
            term = binding[key]
            value = term["value"]
            if term["type"] == "literal":
                value = Literal(
                    value,
                    lang=term.get("xml:lang"),
                    datatype=URIRef(term["datatype"]) if term.get("datatype") else None,
                )
            elif term["type"] == "uri":
                value = URIRef(value)
            row.append((key, normalize_term(value)))
        rows.add(tuple(row))
    return frozenset(rows)
