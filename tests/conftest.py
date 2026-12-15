import pytest


def make_artwork(artwork_id, title="Untitled", gallery="Gallery 240", on_view=True, artist="Some Artist", **extra):
    """Build a fake artwork dict shaped like the app's slimmed API records."""
    artwork = {
        "id": artwork_id,
        "title": title,
        "artist_display": artist,
        "date_display": "1900",
        "gallery_title": gallery,
        "is_on_view": on_view,
        "description": "<p>A <em>fine</em> work.</p>",
        "image_id": f"img-{artwork_id}",
        "style_title": "Impressionism",
    }
    artwork.update(extra)
    return artwork


@pytest.fixture
def app():
    from app import aic, create_app  # imported here so early commits can run tests

    aic.clear_floor_cache()
    return create_app({"SECRET_KEY": "test-secret", "TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def floors():
    """A tiny gallery->floor lookup like AIC's galleries endpoint returns."""
    by_title = {"gallery 200": "2", "gallery 240": "2", "gallery 394": "3", "gallery 10": "1"}
    by_number = {"200": "2", "240": "2", "394": "3", "10": "1", "5": "LL"}
    return by_title, by_number
