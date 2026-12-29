# syntax=docker/dockerfile:1
ARG PYTHON_VERSION=3.14

# ---- dependencies ----
FROM python:${PYTHON_VERSION}-slim AS base-deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements/base.txt /tmp/requirements/base.txt
RUN pip install -r /tmp/requirements/base.txt

FROM base-deps AS dev-deps
COPY requirements/dev.txt /tmp/requirements/dev.txt
RUN pip install -r /tmp/requirements/dev.txt

# ---- shared runtime ----
FROM python:${PYTHON_VERSION}-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
RUN useradd --uid 1000 --create-home --shell /usr/sbin/nologin app
WORKDIR /srv
EXPOSE 8000
ENTRYPOINT ["docker/entrypoint.sh"]

# ---- development: `docker compose up` ----
FROM runtime AS dev
COPY --from=dev-deps /opt/venv /opt/venv
COPY --chown=app:app . .
USER app
CMD ["flask", "--app", "wsgi", "run", "--host", "0.0.0.0", "--port", "8000", "--debug"]

# ---- production (default target) ----
FROM runtime AS production
ENV APP_ENV=production
COPY --from=base-deps /opt/venv /opt/venv
COPY --chown=app:app . .
USER app
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)"]
CMD ["gunicorn", "--config", "docker/gunicorn.conf.py", "wsgi:app"]
