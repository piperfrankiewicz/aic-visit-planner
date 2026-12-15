from app.collection import filter_title_matches, merge_into_collection
from tests.conftest import make_artwork

ARTWORKS = [
    make_artwork(1, "The Red Armchair", artist="Pablo Picasso", on_view=True),
    make_artwork(2, "Armchair Study", artist="Someone Else", on_view=False),
    make_artwork(3, "Chair", artist="Pablo Picasso", on_view=True),
]


def test_partial_title_match_is_case_insensitive():
    assert [a["id"] for a in filter_title_matches(ARTWORKS, "ARMCHAIR")] == [1, 2]


def test_exact_title_match():
    assert [a["id"] for a in filter_title_matches(ARTWORKS, "chair", exact_only=True)] == [3]


def test_artist_filter():
    result = filter_title_matches(ARTWORKS, "chair", artist_filter="picasso")
    assert [a["id"] for a in result] == [1, 3]


def test_only_on_view_filter():
    assert [a["id"] for a in filter_title_matches(ARTWORKS, "armchair", only_on_view=True)] == [1]


def test_no_matches_returns_empty_list():
    assert filter_title_matches(ARTWORKS, "zzz") == []


def test_merge_adds_new_ids():
    ids, category, message = merge_into_collection([10], [make_artwork(1), make_artwork(2)])
    assert ids == [10, 1, 2]
    assert category == "success"
    assert "3/100" in message


def test_merge_skips_duplicates():
    ids, category, _ = merge_into_collection([1], [make_artwork(1)])
    assert ids == [1]
    assert category == "info"


def test_merge_with_no_matches_warns():
    ids, category, message = merge_into_collection([1], [])
    assert ids == [1]
    assert category == "warning"
    assert "No artworks matched" in message


def test_merge_rejects_whole_search_over_limit():
    current = list(range(98))
    matches = [make_artwork(1000), make_artwork(1001), make_artwork(1002)]
    ids, category, message = merge_into_collection(current, matches)
    assert ids == current  # nothing partially added, matching the notebook
    assert category == "warning"
    assert "2 slot(s) remaining" in message


def test_merge_allows_filling_to_exactly_the_limit():
    ids, category, _ = merge_into_collection(list(range(98)), [make_artwork(1000), make_artwork(1001)])
    assert len(ids) == 100
    assert category == "success"
