import html
import os
import re
import time

import requests

ARTWORKS_URL = "https://api.artic.edu/api/v1/artworks"
SEARCH_URL = f"{ARTWORKS_URL}/search"
GALLERIES_URL = "https://api.artic.edu/api/v1/galleries"
IIIF_URL = "https://www.artic.edu/iiif/2/{image_id}/full/{width},/0/default.jpg"

FIELDS = [
    "id",
    "title",
    "artist_display",
    "date_display",
    "gallery_title",
    "is_on_view",
    "description",
    "image_id",
    "style_title",
]

DEFAULT_USER_AGENT = "AIC Visit Planner (class project)"
REQUEST_TIMEOUT = 15            # seconds
FLOOR_CACHE_SECONDS = 24 * 60 * 60

# Floor lookups rarely change, so we keep one copy per process.
# On Render's free tier this resets after every spin-down.
_floor_cache = {"data": None, "fetched_at": 0.0}


class AICError(Exception):
    """Raised when the AIC API cannot be reached or returns bad data."""


def _aic_headers():
    """Return the User-Agent header expected by the AIC API and IIIF server."""
    return {"AIC-User-Agent": os.environ.get("AIC_USER_AGENT", DEFAULT_USER_AGENT)}


def _request(method, url, **kwargs):
    """Send a request to the AIC API and return the decoded JSON body."""
    # AIC asks developers to identify themselves; the value comes from .env
    # so personal contact info never lives in source control.
    headers = _aic_headers()
    try:
        response = requests.request(
            method, url, headers=headers, timeout=REQUEST_TIMEOUT, **kwargs
        )
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise AICError(f"AIC API request failed: {exc}") from exc


def _slim(artwork):
    """Keep only the fields this app uses."""
    return {field: artwork.get(field) for field in FIELDS}


# Artwork lookups
def search_by_title(title_query, limit=100):
    """Full-text search; returns up to `limit` artworks that have a title.

    Matching on the title itself happens afterwards in
    `collection.filter_title_matches`, exactly as in the notebook.
    """
    params = {"q": title_query, "limit": limit, "fields": ",".join(FIELDS)}
    payload = _request("GET", SEARCH_URL, params=params)
    return [_slim(a) for a in payload.get("data", []) if a.get("title")]


def search_by_genre(genre_query, only_on_view=True, limit=25):
    """Search by style_title, optionally restricted to works on view."""
    must_clauses = [{"match": {"style_title": genre_query}}]
    if only_on_view:
        must_clauses.append({"term": {"is_on_view": True}})
    body = {
        "query": {"bool": {"must": must_clauses}},
        "limit": limit,
        "fields": FIELDS,
    }
    payload = _request("POST", SEARCH_URL, json=body)
    return [_slim(a) for a in payload.get("data", [])]


def get_artworks_by_ids(artwork_ids):
    """Fetch many artworks in one request, preserving the order of `artwork_ids`.

    The notebook kept full artwork dicts in memory. A web session cookie is
    only ~4 KB, so the app stores IDs and re-fetches details with `?ids=`.
    """
    if not artwork_ids:
        return []
    params = {
        "ids": ",".join(str(i) for i in artwork_ids),
        "limit": len(artwork_ids),
        "fields": ",".join(FIELDS),
    }
    payload = _request("GET", ARTWORKS_URL, params=params)
    by_id = {a["id"]: _slim(a) for a in payload.get("data", []) if "id" in a}
    return [by_id[i] for i in artwork_ids if i in by_id]


# Gallery floors
def clear_floor_cache():
    """Forget cached gallery data (used by tests)."""
    _floor_cache["data"] = None
    _floor_cache["fetched_at"] = 0.0


def fetch_gallery_floors():
    """Return (floor_by_title, floor_by_number) dictionaries, cached for a day."""
    age = time.time() - _floor_cache["fetched_at"]
    if _floor_cache["data"] is not None and age < FLOOR_CACHE_SECONDS:
        return _floor_cache["data"]

    floor_by_title, floor_by_number = {}, {}
    page = 1
    while True:
        params = {"page": page, "limit": 100, "fields": "id,title,number,floor"}
        payload = _request("GET", GALLERIES_URL, params=params)
        records = payload.get("data", [])
        if not records:
            break

        for gallery in records:
            floor = gallery.get("floor") or "Floor Unknown"
            title = (gallery.get("title") or "").strip()
            number = str(gallery.get("number") or "").strip()
            if title:
                floor_by_title[title.lower()] = floor
            if number:
                floor_by_number[number] = floor

        total_pages = payload.get("pagination", {}).get("total_pages", 1)
        if page >= total_pages:
            break
        page += 1

    _floor_cache["data"] = (floor_by_title, floor_by_number)
    _floor_cache["fetched_at"] = time.time()
    return _floor_cache["data"]


# Display helpers
def clean_html(text):
    """Strip HTML tags and decode entities from an AIC description.

    Returns "" when there is nothing to show; templates supply the fallback
    wording. (The notebook returned the string "None".)
    """
    if not text:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def build_iiif_url(image_id, width=843):
    """Return the IIIF image URL for an artwork, or None if it has no image."""
    if not image_id:
        return None
    return IIIF_URL.format(image_id=image_id, width=width)


def fetch_iiif_image(image_id, width=600):
    """Fetch raw IIIF image bytes and content-type for Flask proxy routes."""
    url = build_iiif_url(image_id, width=width)
    if not url:
        return None
    try:
        response = requests.get(
            url, headers=_aic_headers(), timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise AICError(f"AIC IIIF image request failed: {exc}") from exc

    content_type = response.headers.get("Content-Type", "image/jpeg")
    return response.content, content_type