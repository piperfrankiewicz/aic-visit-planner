import pytest

from app.itinerary import (
    UNASSIGNED,
    UNKNOWN_FLOOR,
    build_itinerary,
    find_unmatched_terms,
    floor_display_name,
    floor_rank,
    gallery_sort_key,
    infer_floor,
    parse_must_see,
)
from tests.conftest import make_artwork


def test_infer_floor_by_exact_title(floors):
    assert infer_floor("Gallery 240", *floors) == "2"


def test_infer_floor_falls_back_to_gallery_number(floors):
    assert infer_floor("Gallery 394 (West Wing)", *floors) == "3"


def test_infer_floor_unknown_gallery(floors):
    assert infer_floor("Gallery 9999", *floors) == UNKNOWN_FLOOR


def test_infer_floor_off_view_is_unassigned(floors):
    assert infer_floor(None, *floors) == UNASSIGNED


@pytest.mark.parametrize(
    "label, expected",
    [("Lower Level", 0), ("LL", 0), ("1", 1), ("2", 2), ("3", 3), (UNKNOWN_FLOOR, 50), (UNASSIGNED, 99)],
)
def test_floor_rank(label, expected):
    assert floor_rank(label) == expected


def test_floor_display_names():
    assert floor_display_name("2") == "Floor 2"
    assert floor_display_name("LL") == "Lower Level"
    assert floor_display_name(UNKNOWN_FLOOR) == UNKNOWN_FLOOR


def test_gallery_sort_key_orders_numerically():
    assert gallery_sort_key("Gallery 9") < gallery_sort_key("Gallery 10")
    assert gallery_sort_key(None)[0] > gallery_sort_key("Gallery 999")[0]


def test_parse_must_see_trims_and_lowercases():
    assert parse_must_see(" Red Armchair , ,Grande Jatte ") == ["red armchair", "grande jatte"]
    assert parse_must_see("") == []
    assert parse_must_see(None) == []


def test_find_unmatched_terms():
    artworks = [make_artwork(1, "The Red Armchair")]
    assert find_unmatched_terms(["armchair", "mona lisa"], artworks) == ["mona lisa"]


def test_default_order_is_floor_then_gallery(floors):
    artworks = [
        make_artwork(1, "Third floor piece", gallery="Gallery 394"),
        make_artwork(2, "Second floor B", gallery="Gallery 240"),
        make_artwork(3, "Second floor A", gallery="Gallery 200"),
    ]
    result = build_itinerary(artworks, *floors)
    assert [s["title"] for s in result["stops"]] == ["Second floor A", "Second floor B", "Third floor piece"]
    assert [s["step"] for s in result["stops"]] == [1, 2, 3]


def test_start_floor_preference_goes_first(floors):
    artworks = [
        make_artwork(1, "Floor two", gallery="Gallery 240"),
        make_artwork(2, "Floor three", gallery="Gallery 394"),
    ]
    result = build_itinerary(artworks, *floors, start_pref="3")
    assert result["stops"][0]["title"] == "Floor three"
    assert [name for name, _ in result["floors"]] == ["3", "2"]


def test_must_see_beats_floor_order(floors):
    artworks = [
        make_artwork(1, "Floor two", gallery="Gallery 240"),
        make_artwork(2, "Floor three star", gallery="Gallery 394"),
    ]
    result = build_itinerary(artworks, *floors, priority_terms=["star"])
    assert result["stops"][0]["title"] == "Floor three star"
    assert result["stops"][0]["is_must_see"] is True


def test_off_view_artworks_are_skipped(floors):
    artworks = [
        make_artwork(1, "Visible", gallery="Gallery 240"),
        make_artwork(2, "Hidden", gallery=None, on_view=False),
    ]
    result = build_itinerary(artworks, *floors)
    assert [s["title"] for s in result["stops"]] == ["Visible"]
    assert [s["title"] for s in result["skipped"]] == ["Hidden"]


def test_on_view_without_gallery_lands_on_unknown_floor(floors):
    result = build_itinerary([make_artwork(1, "Odd", gallery=None, on_view=True)], *floors)
    assert result["stops"][0]["floor"] == UNKNOWN_FLOOR


def test_empty_input(floors):
    assert build_itinerary([], *floors) == {"stops": [], "skipped": [], "floors": []}
