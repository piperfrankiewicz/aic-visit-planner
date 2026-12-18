import re

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app import aic
from app.collection import filter_title_matches, merge_into_collection
from app.config import (
    GENRE_DEFAULT_RESULTS,
    GENRE_MAX_RESULTS,
    GENRE_MIN_RESULTS,
    GENRES,
    MAX_ARTWORKS,
    MAX_QUERY_LENGTH,
    VALID_START_FLOORS,
)
from app.itinerary import build_itinerary, find_unmatched_terms, parse_must_see

bp = Blueprint("main", __name__)

_IMAGE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


# Helpers
def _saved_ids():
    return list(session.get("artwork_ids", []))


def _load_artworks():
    """Fetch full details for every saved artwork ID."""
    return aic.get_artworks_by_ids(_saved_ids())


def _checkbox(name):
    """HTML checkboxes are only submitted when ticked."""
    return request.form.get(name) == "on"


def _add_matches_and_redirect(matches):
    """Shared by both add-forms: merge, flash the result, show the list."""
    ids, category, message = merge_into_collection(_saved_ids(), matches)
    session["artwork_ids"] = ids
    flash(message, category)
    return redirect(url_for("main.show_list"))


def _back_to_index(message):
    flash(message, "danger")
    return redirect(url_for("main.index"))


# Pages
@bp.get("/")
def index():
    return render_template(
        "index.html",
        genres=GENRES,
        max_artworks=MAX_ARTWORKS,
        genre_min=GENRE_MIN_RESULTS,
        genre_max=GENRE_MAX_RESULTS,
        genre_default=GENRE_DEFAULT_RESULTS,
    )


@bp.post("/add/genre")
def add_genre():
    genre = request.form.get("genre", "")
    if genre not in GENRES:
        return _back_to_index("Please choose a genre from the list.")

    try:
        count = int(request.form.get("count", GENRE_DEFAULT_RESULTS))
    except ValueError:
        count = 0
    if not GENRE_MIN_RESULTS <= count <= GENRE_MAX_RESULTS:
        return _back_to_index(
            f"Max pieces must be between {GENRE_MIN_RESULTS} and {GENRE_MAX_RESULTS}."
        )

    matches = aic.search_by_genre(genre, only_on_view=_checkbox("only_on_view"), limit=count)
    return _add_matches_and_redirect(matches)


@bp.post("/add/title")
def add_title():
    query = request.form.get("title", "").strip()
    if not query:
        return _back_to_index("Please enter a non-empty title.")
    if len(query) > MAX_QUERY_LENGTH:
        return _back_to_index(f"Titles can be at most {MAX_QUERY_LENGTH} characters.")

    results = aic.search_by_title(query, limit=MAX_ARTWORKS)
    matches = filter_title_matches(
        results,
        query,
        exact_only=_checkbox("exact_only"),
        artist_filter=request.form.get("artist", ""),
        only_on_view=_checkbox("only_on_view"),
    )
    return _add_matches_and_redirect(matches)


@bp.get("/list")
def show_list():
    return render_template("list.html", artworks=_load_artworks(), max_artworks=MAX_ARTWORKS)


@bp.post("/list/remove/<int:artwork_id>")
def remove_artwork(artwork_id):
    session["artwork_ids"] = [i for i in _saved_ids() if i != artwork_id]
    flash("Artwork removed.", "info")
    return redirect(url_for("main.show_list"))


@bp.post("/list/clear")
def clear_list():
    session["artwork_ids"] = []
    flash("Your list has been cleared.", "info")
    return redirect(url_for("main.show_list"))


@bp.get("/image/<image_id>")
def proxy_image(image_id):
    """Serve AIC IIIF images from the same origin to avoid browser blocks."""
    if not _IMAGE_ID_RE.match(image_id):
        abort(404)
    try:
        fetched = aic.fetch_iiif_image(image_id, width=600)
    except aic.AICError:
        abort(502)
    if not fetched:
        abort(404)

    data, content_type = fetched
    response = Response(data, content_type=content_type)
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response


@bp.get("/plan")
def plan():
    start = request.args.get("start", "auto").strip().lower()
    must_see_raw = request.args.get("must_see", "").strip()
    artworks = _load_artworks()

    errors = []
    if start not in VALID_START_FLOORS:
        errors.append("Invalid floor choice. Please choose one of: " + ", ".join(VALID_START_FLOORS) + ".")

    terms = parse_must_see(must_see_raw)
    unmatched = find_unmatched_terms(terms, artworks)
    if unmatched:
        errors.append(
            "No match found in your list for: " + ", ".join(unmatched)
            + ". Enter matching title(s) or leave the box empty."
        )

    itinerary = None
    if artworks and not errors:
        floor_by_title, floor_by_number = aic.fetch_gallery_floors()
        itinerary = build_itinerary(artworks, floor_by_title, floor_by_number, start, terms)

    return render_template(
        "plan.html",
        itinerary=itinerary,
        errors=errors,
        has_artworks=bool(artworks),
        start=start,
        must_see=must_see_raw,
        start_floors=VALID_START_FLOORS,
    )


@bp.get("/health")
def health():
    """Used by Render's health check. Makes no external calls."""
    return {"status": "ok"}