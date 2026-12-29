"""Entry point for `flask` commands and Gunicorn (`wsgi:app`)."""

from app import create_app

app = create_app()
