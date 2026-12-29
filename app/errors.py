"""Error pages for browsers, JSON for the API and other clients that ask for it."""

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from sqlalchemy.exc import DataError
from werkzeug.exceptions import BadRequest, HTTPException

from app.extensions import db, jwt
from app.services.errors import ServiceError


def wants_json() -> bool:
    if request.path.startswith(("/api/", "/health")):
        return True
    best = request.accept_mimetypes.best_match(["text/html", "application/json"])
    return best == "application/json"


def payload(code: int, status: str, message: str, errors: dict | None = None):
    body = {"code": code, "status": status, "message": message}
    if errors:
        body["errors"] = errors
    return body, code


def init_app(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        # Redirects raised as exceptions carry their own response.
        if error.code is None or error.code < 400:
            return error
        if error.code >= 500:
            db.session.rollback()
        if wants_json():
            # flask-smorest and webargs attach the message and the field errors here.
            data = getattr(error, "data", None) or {}
            message = data.get("message") or error.description or error.name
            response = jsonify(payload(error.code, error.name, message, data.get("messages"))[0])
            response.status_code = error.code
            for name, value in error.get_headers():  # Allow, WWW-Authenticate, Retry-After
                if name.lower() != "content-type":
                    response.headers[name] = value
            return response
        return render_template("errors/error.html", error=error), error.code

    @app.errorhandler(CSRFError)
    def csrf_error(error: CSRFError):
        return http_error(error)

    @app.errorhandler(DataError)
    def data_error(_error: DataError):
        """The database refused a value, for example text that contains a NUL character."""
        db.session.rollback()
        return http_error(BadRequest("A value in the request cannot be stored."))

    @app.errorhandler(ServiceError)
    def service_error(error: ServiceError):
        if wants_json():
            return payload(error.status, type(error).__name__, error.message)
        view = {"code": error.status, "name": "Request refused", "description": error.message}
        return render_template("errors/error.html", error=view), error.status

    @jwt.unauthorized_loader
    @jwt.invalid_token_loader
    def bad_token(reason: str):
        return payload(401, "Unauthorized", reason)

    @jwt.expired_token_loader
    def expired_token(_header, _data):
        return payload(401, "Unauthorized", "The token has expired.")

    @jwt.user_lookup_error_loader
    def unknown_user(_header, _data):
        return payload(401, "Unauthorized", "This account no longer exists.")
