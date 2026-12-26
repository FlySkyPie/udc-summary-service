# udc-summary-query-service

Serve UDC Summary as a UNIX socket service with SPARQL.

## Setup

```shell
pdm install

pdm run start
```

## Usage

```shell
curl --unix-socket /tmp/udc-summary.sock http://localhost/sparql \
    --data-urlencode 'query=SELECT ?s ?label WHERE { ?s <http://www.w3.org/2004/02/skos/core#prefLabel> ?label . FILTER(LANG(?label) = "en") } LIMIT 10' \
    -H 'accept: */*'
```

## Licensing

Original source code and documentation of this project are licensed under the
[MIT + No Capture License (MITNC-1.1)](LICENSE).

The UDC Summary data in `data/udcsummary-skos.rdf` is licensed under the
[Creative Commons Attribution-ShareAlike 3.0 Unported license](LICENSES/CC-BY-SA-3.0.txt).

> Multilingual Universal Decimal Classification Summary (UDCC Publication No. 088)
>
> © UDC Consortium, 2013
>
> Released for use and distribution under the Creative Commons
> Attribution-ShareAlike 3.0 Unported license

Any redistribution of the UDC Summary data should be under the same licence,
with attribution to the UDC Consortium. This project is not endorsed by the
UDC Consortium.
