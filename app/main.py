import threading
from typing import Annotated, Any

import anyio
from fastapi import FastAPI, Form, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pyparsing.exceptions import ParseException
from rdflib import Graph
from rdflib.query import Result

import app.serializers
from app.constants import (
    MAX_CONCURRENT_QUERIES,
    MAX_QUERY_LENGTH,
    MAX_RESULT_ROWS,
    QUERY_TIMEOUT_SECONDS,
)
from app.store.udc import UdcStore
from app.utilities.negotiation import graph_format, select_format
from app.utilities.query import contains_service_clause

_QUERY_SEMAPHORE = threading.BoundedSemaphore(MAX_CONCURRENT_QUERIES)

_PARSE_ERRORS = (SyntaxError, ParseException)


def _query_and_serialize(
    store: Graph, query: str, accept: str | None, format_param: str | None
) -> tuple[bytes, str]:
    try:
        result: Result = store.query(query)
    except _PARSE_ERRORS as exc:
        raise HTTPException(
            status_code=400, detail=f"Invalid SPARQL query: {exc}"
        ) from exc

    result_type = result.type
    if result_type in ("SELECT", "ASK"):
        rdflib_format, media_type = select_format(format_param, accept)
        if result_type == "ASK" and rdflib_format in ("csv", "tsv"):
            raise HTTPException(
                status_code=406,
                detail=f"Format '{rdflib_format}' is not supported for ASK queries",
            )
        if result_type == "SELECT" and len(result.bindings) > MAX_RESULT_ROWS:
            raise HTTPException(
                status_code=413,
                detail=f"Query result exceeds maximum of {MAX_RESULT_ROWS} rows",
            )
        payload = result.serialize(format=rdflib_format)
        return _as_bytes(payload), media_type

    if result_type in ("CONSTRUCT", "DESCRIBE"):
        rdflib_format, media_type = graph_format(format_param, accept)
        if result.graph is not None and len(result.graph) > MAX_RESULT_ROWS:
            raise HTTPException(
                status_code=413,
                detail=f"Query result exceeds maximum of {MAX_RESULT_ROWS} triples",
            )
        payload = result.serialize(format=rdflib_format)
        return _as_bytes(payload), media_type

    raise HTTPException(status_code=400, detail="Unsupported SPARQL query type")


def _as_bytes(payload: bytes | str) -> bytes:
    return payload if isinstance(payload, bytes) else payload.encode("utf-8")


def _run_query(
    store: Graph, query: str, accept: str | None, format_param: str | None
) -> Response:
    if len(query) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=413,
            detail=f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters",
        )
    if contains_service_clause(query):
        raise HTTPException(
            status_code=400,
            detail="SERVICE clause is not allowed",
        )

    if not _QUERY_SEMAPHORE.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="Too many concurrent queries; try again later",
            headers={"Retry-After": "1"},
        )
    try:
        payload, media_type = _query_and_serialize(store, query, accept, format_param)
    finally:
        _QUERY_SEMAPHORE.release()
    return Response(content=payload, media_type=media_type)


async def _run_query_async(
    store: Graph, query: str, accept: str | None, format_param: str | None
) -> Response:
    try:
        with anyio.fail_after(QUERY_TIMEOUT_SECONDS):
            return await anyio.to_thread.run_sync(
                _run_query,
                store,
                query,
                accept,
                format_param,
                abandon_on_cancel=True,
            )
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"Query timed out after {QUERY_TIMEOUT_SECONDS:g} seconds",
        ) from exc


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
async def get_sparql(
    store: UdcStore,
    query: Annotated[str, Query(min_length=1)],
    accept: Annotated[str | None, Header()] = None,
    format: Annotated[str | None, Query()] = None,
) -> Response:
    return await _run_query_async(store, query, accept, format)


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

    return await _run_query_async(store, query, accept, format)
