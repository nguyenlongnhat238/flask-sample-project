"""Custom `flask` commands."""

import secrets

import click
from flask import Flask

from app.extensions import db
from app.models import Category
from app.services import posts, questions, users
from app.services.errors import ServiceError


def init_app(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt=True)
    @click.password_option()
    def create_admin(email: str, name: str, password: str):
        """Create an administrator account."""
        try:
            user = users.register(email, name, password, is_admin=True)
        except ServiceError as exc:
            raise click.ClickException(exc.message) from exc
        click.echo(f"Created administrator {user.email}")

    @app.cli.command("seed")
    @click.option(
        "--password",
        default=lambda: secrets.token_urlsafe(9),
        help="Password of the sample accounts. Default: a random one.",
    )
    def seed(password: str):
        """Fill an empty development database with sample data."""
        # Not `app.debug`: the `flask` command overwrites it.
        if app.config["APP_ENV"] == "production":
            raise click.ClickException("seed does not run in production.")
        if users.count():
            click.echo("The database already has users, nothing to do.")
            return

        admin = users.register("admin@example.com", "Admin", password, is_admin=True)
        author = users.register("author@example.com", "Author", password)
        for name in ("Python", "DevOps", "Databases"):
            posts.create_category(admin, name)
        python = db.session.query(Category).filter_by(slug="python").one()
        for number in range(1, 13):
            posts.create_post(
                author,
                f"Sample post {number}",
                "This post was created by `flask seed`.",
                python.id if number % 2 else None,
            )
        questions.create_question("What is this project?", "A Flask starting point.")
        click.echo("Created 3 categories, 12 posts, admin@example.com and author@example.com.")
        click.echo(f"Both accounts sign in with: {password}")
