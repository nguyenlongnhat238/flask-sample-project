"""Probes for Docker, load balancers and Kubernetes."""

from flask import Blueprint, current_app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db, limiter

bp = Blueprint("health", __name__)
limiter.exempt(bp)


@bp.get("/live")
def live():
    """The process answers. Does not touch any dependency."""
    return {"status": "ok"}


@bp.get("/ready")
def ready():
    """The app can serve traffic: the database answers."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        current_app.logger.exception("Readiness check failed")
        return {"status": "error", "database": "unavailable"}, 503
    return {"status": "ok", "database": "ok"}
