import requests

_handleCache = {}


def getTwitterHandle(artistName):
    if artistName in _handleCache:
        return _handleCache[artistName]

    escaped = (
        artistName
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
        .replace("\r", " ")
        .replace("\t", " ")
    )
    if len(escaped) > 200:
        _handleCache[artistName] = None
        return None
    sparql = f"""
SELECT ?handle WHERE {{
  ?item rdfs:label "{escaped}"@en ;
        wdt:P2002 ?handle .
}}
LIMIT 1
"""
    handle = None
    try:
        resp = requests.get(
            "https://query.wikidata.org/sparql",
            params={"query": sparql, "format": "json"},
            headers={"User-Agent": "SpotifySkipNotifier/1.0"},
            timeout=6,
        )
        bindings = resp.json()["results"]["bindings"]
        if bindings:
            handle = "@" + bindings[0]["handle"]["value"]
    except Exception:
        pass

    _handleCache[artistName] = handle
    return handle
