import pytest
from flask_migrate import check, downgrade, upgrade
from sqlalchemy import inspect
from sqlalchemy.exc import OperationalError

from app import create_app
from app.extensions import db
from app.models import Post, User
from config import DevelopmentConfig, ProductionConfig
from tests.conftest import a_password


def test_health(client):
    assert client.get("/health/live").json == {"status": "ok"}
    assert client.get("/health/ready").json == {"status": "ok", "database": "ok"}


def test_ready_reports_a_broken_database(client, monkeypatch):
    def fail(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("down"))

    monkeypatch.setattr(db.session, "execute", fail)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json["database"] == "unavailable"


def test_unknown_environment():
    with pytest.raises(RuntimeError, match="Unknown APP_ENV"):
        create_app("staging")


def test_production_is_the_default(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "x" * 40)
    assert create_app().debug is False


def test_production_needs_a_secret_key(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "")
    with pytest.raises(RuntimeError, match="SECRET_KEY is required"):
        create_app("production")


def test_production_cookies_are_secure(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "x" * 40)
    monkeypatch.setattr(ProductionConfig, "TRUSTED_PROXIES", 1)
    app = create_app("production")
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["REMEMBER_COOKIE_SECURE"] is True
    assert app.debug is False


def test_forms_need_a_csrf_token(monkeypatch):
    monkeypatch.setattr(DevelopmentConfig, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    response = create_app("development").test_client().post("/auth/login", data={})
    assert response.status_code == 400
    assert b"CSRF" in response.data


def test_login_is_rate_limited(monkeypatch):
    monkeypatch.setattr(DevelopmentConfig, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    monkeypatch.setattr(DevelopmentConfig, "RATELIMIT_STORAGE_URI", "memory://")
    monkeypatch.setattr(DevelopmentConfig, "AUTH_RATE_LIMIT", "2 per minute")
    client = create_app("development").test_client()
    codes = [client.post("/api/v1/auth/login", json={}).status_code for _ in range(3)]
    assert codes == [422, 422, 429]


def test_seed_runs_once(app):
    runner = app.test_cli_runner()
    assert "12 posts" in runner.invoke(args=["seed"]).output
    assert "nothing to do" in runner.invoke(args=["seed"]).output
    assert db.session.query(Post).count() == 12


def test_seed_refuses_production(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "x" * 40)
    result = create_app("production").test_cli_runner().invoke(args=["seed"])
    assert result.exit_code == 1
    assert "does not run in production" in result.output


def test_create_admin(app):
    args = ["create-admin", "--email", "a@example.com", "--name", "A", "--password", a_password()]
    runner = app.test_cli_runner()
    assert runner.invoke(args=args).exit_code == 0
    assert db.session.query(User).one().is_admin is True
    assert "already registered" in runner.invoke(args=args).output


def test_migrations_match_the_models(app):
    db.drop_all()
    upgrade()
    tables = set(inspect(db.engine).get_table_names())
    assert {"users", "posts", "categories", "questions"} <= tables
    check()  # exits when a model change has no migration
    downgrade(revision="base")
    assert set(inspect(db.engine).get_table_names()) == {"alembic_version"}
