import re

UNASSIGNED = "Not on View / Unassigned"
UNKNOWN_FLOOR = "Floor Unknown"
START_FLOOR_RANK = {"lower": 0, "1": 1, "2": 2, "3": 3}


def infer_floor(gallery_title, floor_by_title, floor_by_number):
    """Work out which floor a gallery is on."""
    if not gallery_title:
        return UNASSIGNED

    key = gallery_title.strip().lower()
    if key in floor_by_title:
        return floor_by_title[key]

    # "Gallery 240" -> "240"
    match = re.search(r"\b(\d+[A-Za-z]?)\b", gallery_title)
    if match and match.group(1) in floor_by_number:
        return floor_by_number[match.group(1)]

    return UNKNOWN_FLOOR


def floor_rank(floor_label):
    """Sort order for floors: lower level, 1, 2, 3, unknown, unassigned."""
    text = floor_label.lower()
    if "unassigned" in text:
        return 99
    # "ll" (lower level) is an assumption about how AIC labels the basement;
    # see Open Questions in the requirements document.
    if text.strip() == "ll" or "lower" in text or "basement" in text:
        return 0
    if "1" in text or "first" in text:
        return 1
    if "2" in text or "second" in text:
        return 2
    if "3" in text or "third" in text:
        return 3
    return 50


def floor_display_name(floor_label):
    """Friendly label for the UI: 'Floor 2', 'Lower Level', 'Floor Unknown'."""
    rank = floor_rank(floor_label)
    if rank == 0:
        return "Lower Level"
    if rank in (1, 2, 3) and floor_label.strip().isdigit():
        return f"Floor {floor_label.strip()}"
    return floor_label


def gallery_sort_key(gallery_title):
    """Sort galleries by their number ("Gallery 240" -> 240)."""
    if not gallery_title:
        return (999999, "")
    match = re.search(r"(\d+)", gallery_title)
    number = int(match.group(1)) if match else 999999
    return (number, gallery_title.lower())


def parse_must_see(raw_text):
    """Turn 'a, b ,c' into ['a', 'b', 'c'] (lower-cased, blanks removed)."""
    return [term.strip().lower() for term in (raw_text or "").split(",") if term.strip()]


def find_unmatched_terms(terms, artworks):
    """Return the must-see terms that match none of the collected titles."""
    titles = [(item.get("title") or "").lower() for item in artworks]
    return [term for term in terms if not any(term in title for title in titles)]


def _floor_order(floor, start_pref):
    """(is-not-preferred-floor, floor rank): puts the preferred floor first."""
    rank = floor_rank(floor)
    if start_pref in START_FLOOR_RANK and rank < 90:
        return (0 if rank == START_FLOOR_RANK[start_pref] else 1, rank)
    return (0, rank)


def build_itinerary(artworks, floor_by_title, floor_by_number, start_pref="auto", priority_terms=()):
    """Order artworks into a route.

    Sort order: must-see first, then preferred starting floor, then gallery
    number. Artworks that are off view are returned separately as `skipped`.
    Returns a dict with `stops`, `skipped`, and `floors` (stops grouped by
    floor in the order each floor first appears in the route).
    """
    candidates = []
    for index, item in enumerate(artworks):
        gallery = item.get("gallery_title") or "Not assigned"
        on_view = bool(item.get("is_on_view"))
        floor = infer_floor(gallery if on_view else None, floor_by_title, floor_by_number)
        title = item.get("title") or "Untitled"
        candidates.append({
            "id": item.get("id"),
            "title": title,
            "artist": item.get("artist_display") or "Unknown",
            "gallery": gallery,
            "floor": floor,
            "on_view": on_view,
            "is_must_see": any(term in title.lower() for term in priority_terms),
            "index": index,
        })

    ordered = sorted(
        candidates,
        key=lambda s: (
            0 if s["is_must_see"] else 1,
            _floor_order(s["floor"], start_pref),
            gallery_sort_key(s["gallery"]),
            s["index"],
        ),
    )

    stops = [s for s in ordered if s["on_view"] and s["floor"] != UNASSIGNED]
    skipped = [s for s in ordered if not (s["on_view"] and s["floor"] != UNASSIGNED)]
    for number, stop in enumerate(stops, start=1):
        stop["step"] = number

    floors = {}  # dicts keep insertion order: floors appear as the route reaches them
    for stop in stops:
        floors.setdefault(stop["floor"], []).append(stop)

    return {"stops": stops, "skipped": skipped, "floors": list(floors.items())}
