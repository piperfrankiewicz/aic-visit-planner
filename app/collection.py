from app.config import MAX_ARTWORKS


def filter_title_matches(artworks, query, exact_only=False, artist_filter="", only_on_view=False):
    """Apply the notebook's client-side filters to title-search results."""
    query_norm = query.strip().lower()
    artist_norm = artist_filter.strip().lower()
    matches = []

    for item in artworks:
        title_norm = (item.get("title") or "").strip().lower()
        title_ok = (title_norm == query_norm) if exact_only else (query_norm in title_norm)
        if not title_ok:
            continue
        if artist_norm and artist_norm not in (item.get("artist_display") or "").lower():
            continue
        if only_on_view and not item.get("is_on_view"):
            continue
        matches.append(item)
    return matches


def merge_into_collection(current_ids, matches, max_items=MAX_ARTWORKS):
    """Add new matches to the saved ID list, enforcing the 100-artwork limit.

    Returns (updated_ids, flash_category, message). Like the notebook, a search
    that would push the list past the limit is rejected as a whole rather than
    partially added.
    """
    if not matches:
        return current_ids, "warning", "No artworks matched your filters."

    seen = set(current_ids)
    new_ids = []
    for item in matches:
        artwork_id = item.get("id")
        if artwork_id is not None and artwork_id not in seen:
            seen.add(artwork_id)
            new_ids.append(artwork_id)

    if not new_ids:
        return current_ids, "info", "Those artworks are already in your list."

    remaining = max_items - len(current_ids)
    if len(new_ids) > remaining:
        return (
            current_ids,
            "warning",
            f"Too many artworks! That search returned {len(new_ids)} new pieces, which would "
            f"exceed the {max_items}-piece limit (you have {remaining} slot(s) remaining). "
            "Try a more specific title or filter.",
        )

    updated = current_ids + new_ids
    return (
        updated,
        "success",
        f"Added {len(new_ids)} artwork(s). Current total: {len(updated)}/{max_items}.",
    )
