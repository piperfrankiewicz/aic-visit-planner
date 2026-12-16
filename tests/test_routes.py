from unittest.mock import patch

import pytest

from app import create_app
from tests.conftest import make_artwork


def set_ids(client, ids):
    with client.session_transaction() as session:
        session["artwork_ids"] = ids


def get_ids(client):
    with client.session_transaction() as session:
        return session.get("artwork_ids", [])


def test_app_refuses_to_start_without_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with patch("app.load_dotenv"):  # don't let a local .env mask the missing key
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            create_app()


def test_health(client):
    assert client.get("/health").json == {"status": "ok"}


def test_index_renders_forms(client):
    html = client.get("/").get_data(as_text=True)
    assert "Browse by genre" in html and "Impressionism" in html
    assert "Search for specific artworks" in html


def test_unknown_page_is_friendly_404(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert "Page not found" in response.get_data(as_text=True)


# --- add by genre -----------------------------------------------------------
def test_add_genre_saves_ids_and_redirects(client):
    with patch("app.routes.aic.search_by_genre", return_value=[make_artwork(1), make_artwork(2)]) as search:
        response = client.post("/add/genre", data={"genre": "Cubism", "count": "2", "only_on_view": "on"})
    assert response.status_code == 302 and response.location.endswith("/list")
    assert get_ids(client) == [1, 2]
    search.assert_called_once_with("Cubism", only_on_view=True, limit=2)


def test_add_genre_unchecked_box_means_not_only_on_view(client):
    with patch("app.routes.aic.search_by_genre", return_value=[]) as search:
        client.post("/add/genre", data={"genre": "Cubism", "count": "3"})
    search.assert_called_once_with("Cubism", only_on_view=False, limit=3)


@pytest.mark.parametrize("data", [
    {"genre": "Made Up", "count": "5"},
    {"genre": "Cubism", "count": "0"},
    {"genre": "Cubism", "count": "26"},
    {"genre": "Cubism", "count": "abc"},
])
def test_add_genre_rejects_invalid_input_without_calling_api(client, data):
    with patch("app.routes.aic.search_by_genre") as search:
        response = client.post("/add/genre", data=data)
    assert response.status_code == 302 and response.location.endswith("/")
    search.assert_not_called()
    assert get_ids(client) == []


# --- add by title -----------------------------------------------------------
def test_add_title_filters_and_saves(client):
    results = [make_artwork(1, "The Red Armchair"), make_artwork(2, "Blue Chair")]
    with patch("app.routes.aic.search_by_title", return_value=results):
        client.post("/add/title", data={"title": "armchair"})
    assert get_ids(client) == [1]


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_add_title_rejects_bad_titles(client, title):
    with patch("app.routes.aic.search_by_title") as search:
        response = client.post("/add/title", data={"title": title})
    assert response.status_code == 302
    search.assert_not_called()


def test_add_title_no_match_flashes_warning(client):
    with patch("app.routes.aic.search_by_title", return_value=[make_artwork(1, "Other")]):
        response = client.post("/add/title", data={"title": "zzz"}, follow_redirects=True)
    assert "No artworks matched your filters." in response.get_data(as_text=True)


def test_add_title_enforces_limit(client):
    set_ids(client, list(range(99)))
    results = [make_artwork(1000, "Pair"), make_artwork(1001, "Pair")]
    with patch("app.routes.aic.search_by_title", return_value=results):
        client.post("/add/title", data={"title": "pair"})
    assert len(get_ids(client)) == 99


def test_api_failure_shows_503_page(client):
    from app.aic import AICError
    with patch("app.routes.aic.search_by_title", side_effect=AICError("boom")):
        response = client.post("/add/title", data={"title": "anything"})
    assert response.status_code == 503
    assert "Museum data unavailable" in response.get_data(as_text=True)


# --- list -------------------------------------------------------------------
def test_empty_list_page_makes_no_network_call(client):
    with patch("app.aic.requests.request") as network:
        html = client.get("/list").get_data(as_text=True)
    assert "Your list is empty" in html
    network.assert_not_called()


def test_list_page_shows_cleaned_artwork(client):
    set_ids(client, [1])
    with patch("app.routes.aic.get_artworks_by_ids", return_value=[make_artwork(1, "Water Lilies")]):
        html = client.get("/list").get_data(as_text=True)
    assert "Water Lilies" in html
    assert "A fine work." in html          # HTML tags stripped from the description
    assert "<em>" not in html


def test_list_page_missing_description_and_image(client):
    set_ids(client, [1])
    artwork = make_artwork(1, "Mystery", description=None, image_id=None)
    with patch("app.routes.aic.get_artworks_by_ids", return_value=[artwork]):
        html = client.get("/list").get_data(as_text=True)
    assert "No description available." in html
    assert "No image available." in html


def test_remove_and_clear(client):
    set_ids(client, [1, 2, 3])
    client.post("/list/remove/2")
    assert get_ids(client) == [1, 3]
    client.post("/list/clear")
    assert get_ids(client) == []


# --- plan -------------------------------------------------------------------
@pytest.fixture
def plan_patches(floors):
    artworks = [
        make_artwork(1, "The Red Armchair", gallery="Gallery 394"),
        make_artwork(2, "Water Lilies", gallery="Gallery 240"),
        make_artwork(3, "Hidden Piece", gallery=None, on_view=False),
    ]
    with patch("app.routes.aic.get_artworks_by_ids", return_value=artworks), \
         patch("app.routes.aic.fetch_gallery_floors", return_value=floors):
        yield


def test_plan_empty_list_prompts_user(client):
    html = client.get("/plan").get_data(as_text=True)
    assert "Your list is empty" in html


def test_plan_builds_route(client, plan_patches):
    set_ids(client, [1, 2, 3])
    html = client.get("/plan").get_data(as_text=True)
    assert html.index("Water Lilies") < html.index("The Red Armchair")  # floor 2 before floor 3
    assert "Floor 2" in html and "Floor 3" in html
    assert "Hidden Piece" in html and "skip in-gallery" in html


def test_plan_must_see_first_and_badged(client, plan_patches):
    set_ids(client, [1, 2, 3])
    html = client.get("/plan?must_see=red armchair").get_data(as_text=True)
    assert "Must-see" in html
    assert html.index("The Red Armchair") < html.index("Water Lilies")


def test_plan_unmatched_must_see_shows_error_and_no_route(client, plan_patches):
    set_ids(client, [1, 2, 3])
    html = client.get("/plan?must_see=mona lisa").get_data(as_text=True)
    assert "No match found in your list for: mona lisa" in html
    assert "Suggested visit order" not in html


def test_plan_invalid_start_floor_shows_error(client, plan_patches):
    set_ids(client, [1, 2, 3])
    html = client.get("/plan?start=9").get_data(as_text=True)
    assert "Invalid floor choice" in html
    assert "Suggested visit order" not in html
