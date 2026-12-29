import pytest

from app.extensions import db
from app.models import Post
from tests.conftest import a_password


@pytest.mark.parametrize(
    "path", ["/", "/posts/", "/posts/categories/", "/questions/", "/auth/login", "/auth/register"]
)
def test_public_pages(client, post, path):
    assert client.get(path).status_code == 200


def test_register_signs_in(client):
    form = {
        "name": "Ann",
        "email": "ann@example.com",
        "password": a_password(),
        "confirm": a_password(),
    }
    page = client.post("/auth/register", data=form, follow_redirects=True)
    assert b"Your account is ready." in page.data
    assert b"Sign out" in page.data
    assert client.get("/auth/login").status_code == 302
    assert client.get("/auth/register").status_code == 302


def test_register_shows_errors(client, user):
    form = {"name": "A", "email": user.email, "password": a_password(), "confirm": a_password()}
    assert b"already registered" in client.post("/auth/register", data=form).data
    form["confirm"] = "different"
    assert b"Passwords must match." in client.post("/auth/register", data=form).data


def test_login_and_logout(client, user, login):
    assert b"Wrong email or password." in login(user.email, password="wrong").data
    assert login(user.email).status_code == 302
    assert b"Sign in" in client.post("/auth/logout", follow_redirects=True).data


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/posts/new", "/posts/new"),
        ("https://evil.example", "/"),
        ("//evil.example", "/"),
        ("/\\evil.example", "/"),
    ],
)
def test_login_never_redirects_to_another_site(client, user, target, expected):
    response = client.post(
        "/auth/login",
        query_string={"next": target},
        data={"email": user.email, "password": a_password()},
    )
    assert response.location == expected


def test_new_post_needs_login(client):
    assert "/auth/login" in client.get("/posts/new").location


def test_write_edit_and_delete_a_post(client, user, category, login):
    login(user.email)
    assert client.get("/posts/new").status_code == 200
    form = {"title": "<b>Hi</b>", "content": "Text", "category_id": category.id}
    page = client.post("/posts/new", data=form, follow_redirects=True)
    assert b"&lt;b&gt;Hi&lt;/b&gt;" in page.data

    post = db.session.query(Post).one()
    assert post.category_id == category.id
    assert client.get(f"/posts/{post.id}/edit").status_code == 200
    client.post(
        f"/posts/{post.id}/edit", data={"title": "Hey", "content": "Text", "category_id": ""}
    )
    db.session.refresh(post)
    assert (post.title, post.category_id) == ("Hey", None)

    client.post(f"/posts/{post.id}/delete")
    assert db.session.query(Post).count() == 0


def test_other_users_cannot_change_a_post(client, post, other_user, login):
    login(other_user.email)
    assert client.get(f"/posts/{post.id}/edit").status_code == 403
    assert client.post(f"/posts/{post.id}/delete").status_code == 403


def test_questions_need_login_to_post(client, user, login):
    form = {"content": "Why?", "answer": ""}
    assert "/auth/login" in client.post("/questions/", data=form).location
    login(user.email)
    assert b"No answer yet." in client.post("/questions/", data=form, follow_redirects=True).data


def test_pages_are_split(client, app, user, login):
    app.config["PAGE_SIZE"] = 1
    login(user.email)
    for title in ("One", "Two"):
        client.post("/posts/new", data={"title": title, "content": "-", "category_id": ""})
    assert b"Page 1 of 2" in client.get("/posts/").data


def test_not_found_page(client):
    page = client.get("/missing")
    assert page.status_code == 404
    assert b"404 Not Found" in page.data
