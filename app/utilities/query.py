import re

__all__ = ["contains_service_clause"]

_SERVICE_PATTERN = re.compile(r"(?<![A-Za-z0-9_?:$-])service\b", re.IGNORECASE)
_IRI_PATTERN = re.compile(r"<[^<>\s\"'{}|^`\\]*>")


def contains_service_clause(query: str) -> bool:
    stripped: list[str] = []
    index = 0
    length = len(query)
    while index < length:
        char = query[index]
        if char == "#":
            while index < length and query[index] not in "\r\n":
                index += 1
            stripped.append(" ")
            continue
        if char in ("'", '"'):
            quote = query[index : index + 3]
            if quote not in ('"""', "'''"):
                quote = char
            index += len(quote)
            while index < length:
                if query[index] == "\\":
                    index += 2
                    continue
                if query.startswith(quote, index):
                    index += len(quote)
                    break
                index += 1
            stripped.append(" ")
            continue
        if char == "<":
            match = _IRI_PATTERN.match(query, index)
            if match:
                index = match.end()
                stripped.append(" ")
                continue
        stripped.append(char)
        index += 1
    return _SERVICE_PATTERN.search("".join(stripped)) is not None
