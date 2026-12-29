# Flask Sample Project

[![CI](https://github.com/nguyenlongnhat238/flask-sample-project/actions/workflows/ci.yml/badge.svg)](https://github.com/nguyenlongnhat238/flask-sample-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A starting point for Flask projects: a server-rendered site and a JSON API that share the same business rules, with tests, Docker and CI already in place.

## Features

- **Web pages**: sign up, sign in, posts with search and pagination, categories, questions. CSRF protection on every form.
- **JSON API** under `/api/v1`: JWT access and refresh tokens, input validation, OpenAPI document and Swagger UI.
- **PostgreSQL** with SQLAlchemy 2 and Alembic migrations. **Redis** holds the rate limit counters.
- **Safe defaults**: rate limited sign in, secure cookies in production, no redirect to other sites, no start without a `SECRET_KEY`.
- **Docker**: one multi-stage Dockerfile, a development stack with live reload and a production stack with a non-root user and a read-only filesystem.
- **Quality**: pytest with a 90% coverage floor, Ruff, GitHub Actions, Dependabot.

## Quick start

You need Docker with Compose v2, and `make`.

```bash
git clone https://github.com/nguyenlongnhat238/flask-sample-project.git
cd flask-sample-project
make up     # build, start, apply the migrations
make seed   # optional sample data
```

| URL | What |
|---|---|
| <http://localhost:8000> | Web pages |
| <http://localhost:8000/api/docs> | Swagger UI |
| <http://localhost:8000/health/ready> | Readiness check |

`make seed` creates `admin@example.com` and `author@example.com` and prints their password. It refuses to run in production.

## Commands

| Command | Does |
|---|---|
| `make up` / `make down` | Start or stop the stack |
| `make logs` | Follow the web logs |
| `make test` | Tests with coverage |
| `make lint` / `make format` | Check or fix the style |
| `make migration m="add tags"` | Create a migration from the model changes |
| `make migrate` | Apply the migrations |
| `make shell` | Flask shell |

To create an administrator: `docker compose exec web flask --app wsgi create-admin`.

## Structure

```text
app/
  __init__.py     application factory
  extensions.py   database, login, JWT, rate limit, API
  models/         SQLAlchemy models
  services/       business rules, used by both the web pages and the API
  api/            JSON API: resources and schemas
  auth/ main/ posts/ questions/   web blueprints: routes and forms
  templates/ static/
  errors.py       HTML or JSON errors, depending on the client
  health.py       /health/live and /health/ready
  cli.py          flask seed, flask create-admin
config.py         development, testing and production settings
migrations/       Alembic
docker/           entrypoint and Gunicorn settings
requirements/     base.txt for production, dev.txt adds the tools
tests/
```

Routes and API resources stay thin: they read the input, call a function in `app/services/` and return the result. A broken rule raises a `ServiceError`, and `app/errors.py` turns it into a response. To add a feature, write the model, then the service, then a route or a resource that calls it.

## API

| Method | Path | Access |
|---|---|---|
| POST | `/api/v1/auth/register` | Public |
| POST | `/api/v1/auth/login` | Public |
| POST | `/api/v1/auth/refresh` | Refresh token |
| GET | `/api/v1/auth/me` | Signed in |
| GET | `/api/v1/posts?q=&category=&page=&page_size=` | Public |
| POST | `/api/v1/posts` | Signed in |
| GET | `/api/v1/posts/{id}` | Public |
| PATCH, DELETE | `/api/v1/posts/{id}` | Author or administrator |
| GET | `/api/v1/categories` | Public |
| POST | `/api/v1/categories` | Administrator |
| GET | `/api/v1/questions` | Public |
| POST | `/api/v1/questions` | Signed in |

```bash
TOKEN=$(curl -s localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email": "author@example.com", "password": "<printed by make seed>"}' | jq -r .access_token)

curl localhost:8000/api/v1/posts \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title": "Hello", "content": "First post"}'
```

Errors always have the same shape. `errors` is present only when fields are invalid.

```json
{"code": 422, "status": "Unprocessable Entity", "message": "...", "errors": {"json": {"title": ["..."]}}}
```

## Configuration

Development needs no configuration. For production, copy `.env.example` to `.env`.

| Variable | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | none, required | Signs sessions and tokens |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | required in production | Database account |
| `WEB_PORT` | `8000` | Port on the host |
| `WEB_CONCURRENCY` | `2` | Gunicorn workers |
| `TRUSTED_PROXIES` | `1` in the production stack | Reverse proxies in front of the app |
| `JWT_SECRET_KEY` | `SECRET_KEY` | Separate key for the tokens |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | `15`, `7` | Token lifetimes |
| `AUTH_RATE_LIMIT` | `10 per minute` | Sign in and sign up, per address |
| `SESSION_COOKIE_SECURE` | `true` | Set to `false` only to try the production stack without HTTPS |

Outside Compose the app also reads `DATABASE_URL`, `REDIS_URL` and `APP_ENV`, which is `production` unless you set it. See [`config.py`](config.py).

## Production

```bash
cp .env.example .env    # set SECRET_KEY and POSTGRES_PASSWORD
docker compose -f compose.prod.yml up -d --build --wait
```

Create the first administrator:

```bash
docker compose -f compose.prod.yml exec web flask --app wsgi create-admin
```

The app listens on `127.0.0.1` only. Put a reverse proxy that terminates TLS in front of it, and keep `TRUSTED_PROXIES` equal to the number of proxies. The proxy must set these headers itself, otherwise a client can fake its address and escape the rate limit:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Migrations run when the container starts. With more than one replica, set `RUN_MIGRATIONS=true` on one of them only.

## Without Docker

```bash
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements/dev.txt
export APP_ENV=development
flask --app wsgi db upgrade   # SQLite in instance/app.db
flask --app wsgi run --debug
pytest --cov
```

## License

[MIT](LICENSE)
