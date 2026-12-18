# AIC Visit Planner

A small Flask web app that helps you plan a visit to the **Art Institute of Chicago**.
Pick artworks by genre or title, then get a suggested walking order and a floor-by-floor
route, with your must-see pieces first.

It started as a Google Colab notebook (kept in [`notebooks/`](notebooks/)) and was converted
into a deployable web app for the Freestyle Project.

> **Live demo:** _add your Render URL here_ (free tier: the first load after idle can take about a minute).

## Features

- **Browse by genre** (12 genres, "only on view" filter, 1 to 25 pieces)
- **Search by title** with optional artist filter, exact-match, and on-view filters
- One combined **list of up to 100 artworks** with images and cleaned-up descriptions
- **Plan my visit:** choose a starting level and must-see titles; get a numbered route and a floor map
- Artworks that are not on view are listed separately so you can skip them

## Project layout

```
app/
  __init__.py     App factory, error pages
  config.py       Constants (genres, limits) and environment settings
  aic.py          Art Institute of Chicago API client (all network calls live here)
  collection.py   Rules for building the list (title filters, 100-piece limit)
  itinerary.py    Floor lookup and route ordering
  routes.py       Flask pages
  templates/      Jinja + Bootstrap 5 templates
  static/         Small stylesheet
tests/            Pytest suite (all network calls are mocked)
docs/             Requirements document
notebooks/        Original Colab notebook
wsgi.py           Entry point for Gunicorn / Flask
render.yaml       Render deployment blueprint
```

## Setup

### 1. Get the code

```bash
git clone https://github.com/<your-username>/aic-visit-planner.git
cd aic-visit-planner
```

### 2. Create and activate a virtual environment (Anaconda)

```bash
conda create -n aic-planner python=3.12
conda activate aic-planner
```

### 3. Install dependencies (pip)

```bash
pip install -r requirements-dev.txt
```

### 4. Set environment variables

Copy the template and edit it:

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

| Variable | Required | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | Yes | Signs the session cookie. Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `AIC_USER_AGENT` | Recommended | Identifies your app to the AIC API, e.g. `AIC Visit Planner (you@example.com)` |
| `SESSION_COOKIE_SECURE` | Production only | Set to `1` when served over HTTPS (Render's blueprint does this) |

`.env` is listed in `.gitignore`. **Never commit it.** The AIC API itself needs no API key.

### 5. Run the app

```bash
flask --app wsgi run --debug
```

Open <http://127.0.0.1:5000>. In VS Code you can also press **F5** (the included launch config runs Flask).

### 6. Run the tests

```bash
python -m pytest
```

The tests never call the real AIC API; network calls are mocked. GitHub Actions runs the same
command on every push and pull request (see `.github/workflows/ci.yml`).

## Deploying to Render (free tier)

1. Push the repo to GitHub.
2. In Render: **New > Blueprint**, choose the repo. Render reads `render.yaml`.
3. When prompted, enter a value for `AIC_USER_AGENT`. `SECRET_KEY` is generated for you.
4. Wait for the build, then open the `.onrender.com` URL.

Things to know about the free tier ([Render docs](https://render.com/docs/free)):

- **Cold starts.** A free web service spins down after 15 minutes without traffic, and the next
  request takes about a minute while it starts back up. Render shows a loading page meanwhile.
- **Ephemeral storage.** Local files are wiped on every restart, redeploy, and spin-down. This app
  deliberately writes nothing to disk: your list is stored as artwork IDs in a signed browser
  cookie, so it survives a cold start. The only in-memory data is a cache of gallery-to-floor
  lookups, which is simply re-fetched after a restart.
- **Hours.** Free services share a monthly pool of instance hours; idle (spun-down) time is free.
- Keep `SECRET_KEY` stable. Changing it signs everyone out and empties their lists.

## How it works

1. **Find artworks:** the app queries the [AIC public API](https://api.artic.edu/docs/).
2. **My list:** only artwork IDs are saved in the session cookie (cookies are limited to about 4 KB).
   Details are re-fetched in one batched `?ids=` request when a page loads.
3. **Plan my visit:** galleries are matched to floors using AIC's galleries endpoint, then sorted:
   must-see pieces first, then your starting level, then gallery number.

## Credits and acknowledgments

- Artwork data and images: [Art Institute of Chicago API](https://api.artic.edu/docs/).
- Carried over from the original notebook: image display code was adapted from past OPAN 3243
  assignments; AI was used to conduct HTML cleanup of AIC descriptions and develop the genre dropdown
  widget and the floor-map visual. The web version replaces the notebook widgets and matplotlib
  map with Flask forms and Bootstrap.  AI was also used to format the website in a similar style of AIC's website to provide consistency.