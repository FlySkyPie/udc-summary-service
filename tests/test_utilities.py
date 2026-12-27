import pytest

from app.utilities.query import contains_service_clause


@pytest.mark.parametrize(
    "query,expected",
    [
        ("SELECT * WHERE { SERVICE <http://x> { ?s ?p ?o } }", True),
        ("select * where { ?s ?p ?o . service silent <http://x> {?s ?p ?o} }", True),
        (
            "SELECT * WHERE { { SELECT * WHERE { SERVICE <http://x> { ?s ?p ?o } } } }",
            True,
        ),
        ("SELECT * WHERE { ?s ?p ?o } FILTER(?o = 'SERVICE')", False),
        ('SELECT * WHERE { ?s ?p "SERVICE <http://x>" }', False),
        ("SELECT ?service WHERE { ?service ?p ?o }", False),
        ("SELECT * WHERE { ?s ?p ?o } # SERVICE", False),
        ("SELECT * WHERE { ?s <http://ex/SERVICE> ?o }", False),
        ("SELECT * WHERE { ?s ?p ?o . FILTER(?x < 5 && ?y > 3) }", False),
    ],
)
def test_contains_service_clause(query, expected):
    assert contains_service_clause(query) is expected
