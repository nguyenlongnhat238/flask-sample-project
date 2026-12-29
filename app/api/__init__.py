"""JSON API under /api/v1. Interactive docs: /api/docs."""

from flask_smorest import Api

from app.extensions import csrf


def register_api(api: Api) -> None:
    from app.api import auth, posts, questions

    for module in (auth, posts, questions):
        # The API authenticates with a bearer token, not a cookie, so CSRF does not apply.
        csrf.exempt(module.blp)
        api.register_blueprint(module.blp)
