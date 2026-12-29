import pytest

from tests.conftest import a_password


def test_register_login_refresh_and_me(client):
    body = {"email": "New@Example.com", "name": "New", "password": a_password()}
    created = client.post("/api/v1/auth/register", json=body)
    assert created.status_code == 201
    assert created.json["email"] == "new@example.com"
    assert "password" not in created.json

    tokens = client.post(
        "/api/v1/auth/login", json={"email": "new@example.com", "password": a_password()}
    ).json
    refreshed = client.post(
        "/api/v1/auth/refresh", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )
    me = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {refreshed.json['access_token']}"}
    )
    assert me.json["name"] == "New"


def test_register_refuses_a_used_email(client, user):
    body = {"email": user.email, "name": "Again", "password": a_password()}
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_register_validates_input(client):
    body = {"email": "nope", "name": "", "password": "short"}
    response = client.post("/api/v1/auth/register", json=body)
    assert response.status_code == 422
    assert set(response.json["errors"]["json"]) == {"email", "name", "password"}


def test_errors_keep_their_headers(client):
    response = client.delete("/api/v1/posts")
    assert response.status_code == 405
    assert "GET" in response.headers["Allow"]


@pytest.mark.parametrize("email", ["user@example.com", "nobody@example.com"])
def test_login_refuses_bad_credentials(client, user, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})
    assert response.status_code == 401
    assert response.json["message"] == "Wrong email or password."


def test_access_token_cannot_refresh(client, user, token):
    assert client.post("/api/v1/auth/refresh", headers=token(user.email)).status_code == 401


def test_writing_needs_a_token(client):
    response = client.post("/api/v1/posts", json={"title": "x", "content": "y"})
    assert response.status_code == 401
    assert response.json["status"] == "Unauthorized"


def test_post_lifecycle(client, user, category, token):
    headers = token(user.email)
    body = {"title": "Title", "content": "Text", "category_id": category.id}
    created = client.post("/api/v1/posts", json=body, headers=headers)
    assert created.status_code == 201
    assert created.json["category"]["slug"] == "co-so-du-lieu"
    assert created.json["author"] == {"id": user.id, "name": "User"}

    url = f"/api/v1/posts/{created.json['id']}"
    assert client.patch(url, json={"title": "New"}, headers=headers).json["title"] == "New"
    assert client.get(url).json["content"] == "Text"
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url).status_code == 404


def test_only_the_author_or_an_admin_can_change_a_post(client, post, other_user, admin, token):
    url = f"/api/v1/posts/{post.id}"
    refused = client.patch(url, json={"title": "Mine"}, headers=token(other_user.email))
    assert refused.status_code == 403
    assert client.delete(url, headers=token(other_user.email)).status_code == 403
    assert client.delete(url, headers=token(admin.email)).status_code == 204


def test_post_refuses_an_unknown_category(client, user, token):
    body = {"title": "T", "content": "C", "category_id": 999}
    assert client.post("/api/v1/posts", json=body, headers=token(user.email)).status_code == 400


def test_list_filters_and_paginates(client, user, post, token):
    headers = token(user.email)
    for number in range(3):
        client.post("/api/v1/posts", json={"title": f"N{number}", "content": "-"}, headers=headers)

    page = client.get("/api/v1/posts?page_size=2").json
    assert (page["total"], page["pages"], len(page["items"])) == (4, 2, 2)
    assert client.get("/api/v1/posts?q=hello").json["total"] == 1
    assert client.get("/api/v1/posts?q=%25").json["total"] == 0  # LIKE wildcards are escaped
    assert client.get("/api/v1/posts?category=co-so-du-lieu").json["total"] == 1
    assert client.get("/api/v1/posts?page_size=1000").status_code == 422


def test_only_admins_create_categories(client, user, admin, token):
    url, body = "/api/v1/categories", {"name": "DevOps"}
    assert client.post(url, json=body, headers=token(user.email)).status_code == 403
    assert client.post(url, json=body, headers=token(admin.email)).status_code == 201
    assert client.post(url, json=body, headers=token(admin.email)).status_code == 409
    assert client.post(url, json={"name": "!!"}, headers=token(admin.email)).status_code == 400
    assert [c["slug"] for c in client.get(url).json] == ["devops"]


def test_questions(client, user, token):
    body = {"content": "Why?", "answer": "Because."}
    assert client.post("/api/v1/questions", json=body, headers=token(user.email)).status_code == 201
    assert client.get("/api/v1/questions").json[0]["content"] == "Why?"


def test_openapi_document(client):
    paths = client.get("/api/openapi.json").json["paths"]
    assert "/api/v1/posts/{post_id}" in paths
    assert client.get("/api/docs").status_code == 200


@pytest.mark.parametrize("path", ["posts", "categories", "questions"])
def test_every_write_needs_a_token(client, path):
    assert client.post(f"/api/v1/{path}", json={}).status_code == 401


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("posts", {"title": "   ", "content": "x"}),
        ("posts", {"title": "x" * 151, "content": "x"}),
        ("categories", {"name": " "}),
        ("questions", {"content": "  "}),
    ],
)
def test_blank_or_long_values_are_refused(client, admin, token, path, body):
    response = client.post(f"/api/v1/{path}", json=body, headers=token(admin.email))
    assert response.status_code == 422


def test_update_validates_input(client, user, post, token):
    url = f"/api/v1/posts/{post.id}"
    assert client.patch(url, json={"title": " "}, headers=token(user.email)).status_code == 422


def test_odd_queries_never_break_the_list(client, post):
    huge = "9" * 25
    assert client.get(f"/api/v1/posts?page={huge}").status_code == 422
    assert client.get(f"/posts/?page={huge}").status_code == 200
    assert client.get("/api/v1/posts?q=%00").status_code in {200, 400}  # PostgreSQL refuses NUL
