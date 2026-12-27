from rdflib import plugin
from rdflib.query import ResultSerializer

plugin.register(
    "tsv",
    ResultSerializer,
    "app.serializers.sparql_tsv",
    "TSVResultSerializer",
)
plugin.register(
    "text/tab-separated-values",
    ResultSerializer,
    "app.serializers.sparql_tsv",
    "TSVResultSerializer",
)
