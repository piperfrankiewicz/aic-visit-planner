import os

# --- Limits carried over from the notebook ---------------------------------
MAX_ARTWORKS = 100          # AIC API returns at most 100 records per request
GENRE_MIN_RESULTS = 1
GENRE_MAX_RESULTS = 25      # notebook slider: min=1, max=25
GENRE_DEFAULT_RESULTS = 5
MAX_QUERY_LENGTH = 200      # not in the notebook; guards against absurd input

GENRES = [
    "Gothic",
    "Renaissance",
    "Baroque",
    "Impressionism",
    "Post-Impressionism",
    "Cubism",
    "Surrealism",
    "Modernism",
    "Abstract Expressionism",
    "Pop Art",
    "Contemporary",
    "Japanese",
]

VALID_START_FLOORS = ("auto", "lower", "1", "2", "3")


def load_settings():
    """Read settings from environment variables (see .env.example).

    SECRET_KEY is required so the session cookie can be signed. We refuse to
    start without it rather than falling back to a hard-coded default.
    """
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and set a value "
            "(see README, 'Environment variables')."
        )
    return {
        "SECRET_KEY": secret_key,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        # Set SESSION_COOKIE_SECURE=1 in production (Render serves over HTTPS).
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
    }
