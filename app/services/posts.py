import re
import unicodedata

from flask_sqlalchemy.pagination import Pagination
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Category, Post, User
from app.services.errors import ConflictError, PermissionDeniedError, ServiceError


def slugify(value: str) -> str:
    value = value.replace("đ", "d").replace("Đ", "D")
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")


def list_posts(
    page: int = 1, per_page: int = 10, search: str = "", category: str = ""
) -> Pagination:
    query = (
        select(Post)
        .options(joinedload(Post.author), joinedload(Post.category))
        .order_by(Post.created_at.desc(), Post.id.desc())
    )
    if search:
        query = query.where(
            or_(
                Post.title.icontains(search, autoescape=True),
                Post.content.icontains(search, autoescape=True),
            )
        )
    if category:
        query = query.join(Post.category).where(Category.slug == category)
    return db.paginate(query, page=page, per_page=per_page, max_per_page=100, error_out=False)


def create_post(author: User, title: str, content: str, category_id: int | None = None) -> Post:
    _check_category(category_id)
    post = Post(title=title.strip(), content=content, category_id=category_id, author=author)
    db.session.add(post)
    db.session.commit()
    return post


def update_post(post: Post, user: User, **changes) -> Post:
    _check_owner(post, user)
    if "category_id" in changes:
        _check_category(changes["category_id"])
    if "title" in changes:
        changes["title"] = changes["title"].strip()
    for field in ("title", "content", "category_id"):
        if field in changes:
            setattr(post, field, changes[field])
    db.session.commit()
    return post


def delete_post(post: Post, user: User) -> None:
    _check_owner(post, user)
    db.session.delete(post)
    db.session.commit()


def list_categories() -> list[Category]:
    return list(db.session.scalars(select(Category).order_by(Category.name)))


def create_category(user: User, name: str) -> Category:
    if not user.is_admin:
        raise PermissionDeniedError("Only administrators can create categories.")
    slug = slugify(name)
    if not slug:
        raise ServiceError("The name needs at least one letter or digit.")
    category = Category(name=name.strip(), slug=slug)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("This category already exists.") from exc
    return category


def _check_owner(post: Post, user: User) -> None:
    if not post.can_edit(user):
        raise PermissionDeniedError("You can only change your own posts.")


def _check_category(category_id: int | None) -> None:
    if category_id is not None and db.session.get(Category, category_id) is None:
        raise ServiceError("This category does not exist.")
