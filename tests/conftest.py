import functools
import secrets

import pytest

from app import create_app
from app.extensions import db
from app.services import posts, users


@functools.cache
def a_password() -> str:
    """Random on each run, so that no credential is stored in the repository."""
    return secrets.token_urlsafe(16)


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(app):
    return users.register("user@example.com", "User", a_password())


@pytest.fixture
def other_user(app):
    return users.register("other@example.com", "Other", a_password())


@pytest.fixture
def admin(app):
    return users.register("admin@example.com", "Admin", a_password(), is_admin=True)


@pytest.fixture
def category(admin):
    return posts.create_category(admin, "Cơ sở dữ liệu")


@pytest.fixture
def post(user, category):
    return posts.create_post(user, "First post", "Hello world", category.id)


@pytest.fixture
def token(client):
    def get(email: str) -> dict:
        response = client.post(
            "/api/v1/auth/login", json={"email": email, "password": a_password()}
        )
        return {"Authorization": f"Bearer {response.json['access_token']}"}

    return get


@pytest.fixture
def login(client):
    def do(email: str, **fields):
        data = {"email": email, "password": a_password()} | fields
        return client.post("/auth/login", data=data)

    return do
