"""Application factory."""

import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app import cli, errors
from app.extensions import csrf, db, jwt, limiter, login_manager, migrate, rest_api
from config import CONFIGS


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.environ.get("APP_ENV", "development")
    if config_name not in CONFIGS:
        raise RuntimeError(f"Unknown APP_ENV {config_name!r}, use one of {sorted(CONFIGS)}")

    app = Flask(__name__)
    app.config.from_object(CONFIGS[config_name])
    app.config["APP_ENV"] = config_name
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is required when APP_ENV is 'production'")

    if hops := app.config["TRUSTED_PROXIES"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops)

    register_extensions(app)
    register_blueprints(app)
    errors.init_app(app)
    cli.init_app(app)
    return app


def register_extensions(app: Flask) -> None:
    from app import models  # noqa: F401  (tables must be known to Flask-Migrate)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)
    rest_api.init_app(app)


def register_blueprints(app: Flask) -> None:
    from app.api import register_api
    from app.auth import bp as auth_bp
    from app.health import bp as health_bp
    from app.main import bp as main_bp
    from app.posts import bp as posts_bp
    from app.questions import bp as questions_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(health_bp, url_prefix="/health")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(posts_bp, url_prefix="/posts")
    app.register_blueprint(questions_bp, url_prefix="/questions")
    register_api(rest_api)
