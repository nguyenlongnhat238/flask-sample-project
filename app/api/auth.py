from flask import current_app
from flask.views import MethodView
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    current_user,
    get_jwt_identity,
    jwt_required,
)
from flask_smorest import Blueprint, abort

from app.api.schemas import (
    AccessTokenSchema,
    LoginSchema,
    RegisterSchema,
    TokenSchema,
    UserSchema,
)
from app.extensions import db, jwt, limiter
from app.models import User
from app.services import users

blp = Blueprint("api_auth", __name__, url_prefix="/api/v1/auth", description="Accounts and tokens")

BEARER = [{"bearerAuth": []}]


@jwt.user_lookup_loader
def load_api_user(_header, data) -> User | None:
    return db.session.get(User, int(data["sub"]))


def auth_limit() -> str:
    return current_app.config["AUTH_RATE_LIMIT"]


@blp.route("/register")
class Register(MethodView):
    decorators = [limiter.limit(auth_limit)]

    @blp.arguments(RegisterSchema)
    @blp.response(201, UserSchema)
    @blp.alt_response(409, description="The email is already registered")
    def post(self, data):
        return users.register(**data)


@blp.route("/login")
class Login(MethodView):
    decorators = [limiter.limit(auth_limit)]

    @blp.arguments(LoginSchema)
    @blp.response(200, TokenSchema)
    @blp.alt_response(401, description="Wrong email or password")
    def post(self, data):
        user = users.authenticate(**data)
        if user is None:
            abort(401, message="Wrong email or password.")
        identity = str(user.id)
        return {
            "access_token": create_access_token(identity),
            "refresh_token": create_refresh_token(identity),
        }


@blp.route("/refresh")
class Refresh(MethodView):
    @jwt_required(refresh=True)
    @blp.doc(security=BEARER)
    @blp.response(200, AccessTokenSchema)
    def post(self):
        """Exchange a refresh token for a new access token."""
        return {"access_token": create_access_token(get_jwt_identity())}


@blp.route("/me")
class Me(MethodView):
    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.response(200, UserSchema)
    def get(self):
        return current_user
