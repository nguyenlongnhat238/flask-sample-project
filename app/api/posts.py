from flask.views import MethodView
from flask_jwt_extended import current_user, jwt_required
from flask_smorest import Blueprint

from app.api.auth import BEARER
from app.api.schemas import (
    CategorySchema,
    PostPageSchema,
    PostQuerySchema,
    PostSchema,
    PostUpdateSchema,
)
from app.extensions import db
from app.models import Post
from app.services import posts

blp = Blueprint("api_posts", __name__, url_prefix="/api/v1", description="Posts and categories")


@blp.route("/posts")
class PostList(MethodView):
    @blp.arguments(PostQuerySchema, location="query")
    @blp.response(200, PostPageSchema)
    def get(self, query):
        page = posts.list_posts(
            page=query["page"],
            per_page=query["page_size"],
            search=query["q"],
            category=query["category"],
        )
        return {"items": page.items, "page": page.page, "pages": page.pages, "total": page.total}

    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.arguments(PostSchema)
    @blp.response(201, PostSchema)
    def post(self, data):
        return posts.create_post(current_user, **data)


@blp.route("/posts/<int:post_id>")
class PostDetail(MethodView):
    @blp.response(200, PostSchema)
    def get(self, post_id):
        return db.get_or_404(Post, post_id)

    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.arguments(PostUpdateSchema(partial=True))
    @blp.response(200, PostSchema)
    @blp.alt_response(403, description="Not the author")
    def patch(self, data, post_id):
        return posts.update_post(db.get_or_404(Post, post_id), current_user, **data)

    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.response(204)
    @blp.alt_response(403, description="Not the author")
    def delete(self, post_id):
        posts.delete_post(db.get_or_404(Post, post_id), current_user)


@blp.route("/categories")
class CategoryList(MethodView):
    @blp.response(200, CategorySchema(many=True))
    def get(self):
        return posts.list_categories()

    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.arguments(CategorySchema)
    @blp.response(201, CategorySchema)
    @blp.alt_response(403, description="Administrators only")
    def post(self, data):
        return posts.create_category(current_user, data["name"])
