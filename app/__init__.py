from dotenv import load_dotenv
from flask import Flask, render_template, session

from app import aic
from app.config import load_settings
from app.itinerary import floor_display_name


def create_app(test_config=None):
    """Application factory. Pass `test_config` in tests to skip env loading."""
    load_dotenv()  # reads .env for local development; harmless on Render
    app = Flask(__name__)
    app.config.update(test_config if test_config is not None else load_settings())

    from app.routes import bp
    app.register_blueprint(bp)

    app.jinja_env.filters["clean_html"] = aic.clean_html
    app.jinja_env.filters["iiif_url"] = aic.build_iiif_url
    app.jinja_env.filters["floor_name"] = floor_display_name

    @app.context_processor
    def inject_collection_count():
        return {"collection_count": len(session.get("artwork_ids", []))}

    @app.errorhandler(aic.AICError)
    def handle_aic_error(error):
        app.logger.warning("AIC API problem: %s", error)
        return render_template(
            "error.html",
            title="Museum data unavailable",
            message="We couldn't reach the Art Institute of Chicago's API. "
                    "Please wait a moment and try again.",
        ), 503

    @app.errorhandler(404)
    def handle_not_found(_error):
        return render_template(
            "error.html", title="Page not found", message="That page doesn't exist."
        ), 404

    return app
