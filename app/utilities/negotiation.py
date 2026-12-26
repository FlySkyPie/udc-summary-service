from fastapi import HTTPException

from app.constants import (
    DEFAULT_GRAPH_FORMAT,
    DEFAULT_SELECT_FORMAT,
    GRAPH_FORMATS,
    SELECT_FORMATS,
)

__all__ = ["select_format", "graph_format"]


def select_format(format_param: str | None, accept: str | None) -> tuple[str, str]:
    if format_param:
        candidate = format_param.strip().lower()
        if candidate in SELECT_FORMATS:
            return SELECT_FORMATS[candidate]
        raise HTTPException(
            status_code=406,
            detail=f"Unsupported format for SPARQL results: {format_param}",
        )
    if accept:
        accepted = [part.split(";")[0].strip().lower() for part in accept.split(",")]
        for media_type in accepted:
            if media_type in SELECT_FORMATS:
                return SELECT_FORMATS[media_type]
            if media_type in ("*/*", "application/json"):
                return DEFAULT_SELECT_FORMAT
    return DEFAULT_SELECT_FORMAT


def graph_format(format_param: str | None, accept: str | None) -> tuple[str, str]:
    if format_param:
        candidate = format_param.strip().lower()
        if candidate in GRAPH_FORMATS:
            return GRAPH_FORMATS[candidate]
        raise HTTPException(
            status_code=406,
            detail=f"Unsupported format for RDF graph: {format_param}",
        )
    if accept:
        accepted = [part.split(";")[0].strip().lower() for part in accept.split(",")]
        for media_type in accepted:
            if media_type in GRAPH_FORMATS:
                return GRAPH_FORMATS[media_type]
            if media_type in ("*/*", "text/plain"):
                return DEFAULT_GRAPH_FORMAT
    return DEFAULT_GRAPH_FORMAT
