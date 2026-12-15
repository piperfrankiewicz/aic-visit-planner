from unittest.mock import MagicMock, patch

import pytest
import requests

from app import aic
from tests.conftest import make_artwork


def fake_response(payload):
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


def test_clean_html_strips_tags_and_entities():
    assert aic.clean_html("<p>Tom &amp; Jerry&rsquo;s <b>show</b></p>") == "Tom & Jerry\u2019s show"


@pytest.mark.parametrize("empty", [None, ""])
def test_clean_html_empty_returns_empty_string(empty):
    assert aic.clean_html(empty) == ""


def test_build_iiif_url():
    assert aic.build_iiif_url("abc") == "https://www.artic.edu/iiif/2/abc/full/843,/0/default.jpg"
    assert aic.build_iiif_url("abc", width=200).endswith("/full/200,/0/default.jpg")
    assert aic.build_iiif_url(None) is None


def test_search_by_title_drops_untitled_and_extra_fields():
    payload = {"data": [make_artwork(1, "Keep", extra_field="x"), {"id": 2, "title": None}]}
    with patch("app.aic.requests.request", return_value=fake_response(payload)) as mocked:
        results = aic.search_by_title("keep")
    assert [r["id"] for r in results] == [1]
    assert "extra_field" not in results[0]
    assert mocked.call_args.kwargs["params"]["q"] == "keep"


def test_search_by_genre_builds_on_view_filter():
    with patch("app.aic.requests.request", return_value=fake_response({"data": []})) as mocked:
        aic.search_by_genre("Cubism", only_on_view=True, limit=3)
    body = mocked.call_args.kwargs["json"]
    assert mocked.call_args.args[0] == "POST"
    assert {"term": {"is_on_view": True}} in body["query"]["bool"]["must"]
    assert body["limit"] == 3


def test_search_by_genre_without_on_view_filter():
    with patch("app.aic.requests.request", return_value=fake_response({"data": []})) as mocked:
        aic.search_by_genre("Cubism", only_on_view=False)
    assert len(mocked.call_args.kwargs["json"]["query"]["bool"]["must"]) == 1


def test_get_artworks_by_ids_preserves_requested_order():
    payload = {"data": [make_artwork(2, "Two"), make_artwork(1, "One")]}
    with patch("app.aic.requests.request", return_value=fake_response(payload)) as mocked:
        results = aic.get_artworks_by_ids([1, 2, 99])
    assert [r["id"] for r in results] == [1, 2]  # 99 was not returned, so it is dropped
    assert mocked.call_args.kwargs["params"]["ids"] == "1,2,99"
    assert mocked.call_args.kwargs["params"]["limit"] == 3


def test_get_artworks_by_ids_empty_makes_no_request():
    with patch("app.aic.requests.request") as mocked:
        assert aic.get_artworks_by_ids([]) == []
    mocked.assert_not_called()


def test_network_failure_raises_aic_error():
    with patch("app.aic.requests.request", side_effect=requests.ConnectionError("down")):
        with pytest.raises(aic.AICError):
            aic.search_by_title("anything")


def test_bad_json_raises_aic_error():
    response = MagicMock()
    response.raise_for_status.return_value = None
    response.json.side_effect = ValueError("not json")
    with patch("app.aic.requests.request", return_value=response):
        with pytest.raises(aic.AICError):
            aic.search_by_title("anything")


def test_user_agent_comes_from_environment(monkeypatch):
    monkeypatch.setenv("AIC_USER_AGENT", "Tester (me@example.com)")
    with patch("app.aic.requests.request", return_value=fake_response({"data": []})) as mocked:
        aic.search_by_title("x")
    assert mocked.call_args.kwargs["headers"] == {"AIC-User-Agent": "Tester (me@example.com)"}


def test_fetch_gallery_floors_paginates_and_caches():
    aic.clear_floor_cache()
    pages = [
        fake_response({
            "data": [{"title": "Gallery 240", "number": "240", "floor": "2"}],
            "pagination": {"total_pages": 2},
        }),
        fake_response({
            "data": [{"title": "Gallery 5", "number": "5", "floor": None}],
            "pagination": {"total_pages": 2},
        }),
    ]
    with patch("app.aic.requests.request", side_effect=pages) as mocked:
        by_title, by_number = aic.fetch_gallery_floors()
        aic.fetch_gallery_floors()  # second call should come from the cache
    assert mocked.call_count == 2
    assert by_title["gallery 240"] == "2"
    assert by_number["5"] == "Floor Unknown"
    aic.clear_floor_cache()
