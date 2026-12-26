import threading
from typing import Annotated, Any

from fastapi import FastAPI, Form, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from rdflib import Graph
from rdflib.query import Result, ResultRow
from rdflib.plugins.sparql import prepareQuery

from app.store.udc import UdcStore
from app.constants import MAX_QUERY_LENGTH
from app.utilities.negotiation import select_format, graph_format

QUERY_LOCK = threading.Lock()


def _serialize_tsv(result: Result) -> str:
    vars_ = [str(var) for var in (result.vars or [])]
    lines = ["\t".join(f"?{name}" for name in vars_)]
    for row in result:
        if not isinstance(row, ResultRow):
            continue
        cells = []
        for term in row:
            if term is None:
                cells.append("")
            else:
                cells.append(term.n3())
        lines.append("\t".join(cells))
    return "\n".join(lines) + "\n"


def _run_query(
    store: Graph, query: str, accept: str | None, format_param: str | None
) -> Response:
    if len(query) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=413,
            detail=f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters",
        )
    try:
        prepareQuery(query)
    except Exception as exc:  # rdflib raises ParseException subclasses
        raise HTTPException(
            status_code=400, detail=f"Invalid SPARQL query: {exc}"
        ) from exc

    with QUERY_LOCK:
        result: Result = store.query(query)

    result_type = result.type
    if result_type in ("SELECT", "ASK"):
        rdflib_format, media_type = select_format(format_param, accept)
        if result_type == "ASK" and rdflib_format in ("csv", "tsv"):
            raise HTTPException(
                status_code=406,
                detail=f"Format '{rdflib_format}' is not supported for ASK queries",
            )
        if rdflib_format == "tsv" and result_type == "SELECT":
            payload = _serialize_tsv(result).encode("utf-8")
        else:
            payload = result.serialize(format=rdflib_format)
        return Response(content=payload, media_type=media_type)

    if result_type in ("CONSTRUCT", "DESCRIBE"):
        rdflib_format, media_type = graph_format(format_param, accept)
        payload = result.serialize(format=rdflib_format)
        return Response(content=payload, media_type=media_type)

    raise HTTPException(status_code=400, detail="Unsupported SPARQL query type")


app = FastAPI(title="UDC Summary Query Service")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": message}},
        headers=exc.headers,
    )


@app.get("/")
async def index() -> dict[str, Any]:
    return {
        "service": "udc-summary-query-service",
        "endpoint": "/sparql",
        "methods": ["GET", "POST"],
        "health": "/healthz",
        "data": {
            "title": "Multilingual Universal Decimal Classification Summary (UDCC Publication No. 088)",
            "copyright": "© UDC Consortium, 2013",
            "license": "CC-BY-SA-3.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
        },
        "example_query": 'SELECT ?s ?label WHERE { ?s <http://www.w3.org/2004/02/skos/core#prefLabel> ?label . FILTER(LANG(?label) = "en") } LIMIT 10',
    }


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/sparql")
def get_sparql(
    store: UdcStore,
    query: Annotated[str, Query(min_length=1)],
    accept: Annotated[str | None, Header()] = None,
    format: Annotated[str | None, Query()] = None,
) -> Response:
    return _run_query(store, query, accept, format)


@app.post("/sparql")
async def post_sparql(
    store: UdcStore,
    request: Request,
    accept: Annotated[str | None, Header()] = None,
    content_type: Annotated[str | None, Header()] = None,
    query: Annotated[str | None, Form()] = None,
    format: Annotated[str | None, Form()] = None,
) -> Response:
    if query is None and content_type is not None:
        media_type = content_type.split(";")[0].strip().lower()
        if media_type == "application/sparql-query":
            query = (await request.body()).decode("utf-8")
        elif media_type not in (
            "application/x-www-form-urlencoded",
            "multipart/form-data",
        ):
            raise HTTPException(
                status_code=415,
                detail="Unsupported media type. Use application/sparql-query or application/x-www-form-urlencoded",
            )

    if not query:
        raise HTTPException(
            status_code=400, detail="Missing required 'query' parameter"
        )

    return _run_query(store, query, accept, format)
