from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Post
from app.posts import bp
from app.posts.forms import PostForm
from app.services import posts


@bp.get("/")
def index():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    page = posts.list_posts(
        page=min(request.args.get("page", 1, type=int), 100_000),
        per_page=current_app.config["PAGE_SIZE"],
        search=search,
        category=category,
    )
    return render_template("posts/index.html", page=page, search=search, category=category)


@bp.get("/categories/")
def categories():
    return render_template("posts/categories.html", categories=posts.list_categories())


@bp.get("/<int:post_id>")
def detail(post_id: int):
    return render_template("posts/detail.html", post=db.get_or_404(Post, post_id))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = PostForm()
    form.set_categories(posts.list_categories())
    if form.validate_on_submit():
        post = posts.create_post(
            current_user, form.title.data, form.content.data, form.category_id.data
        )
        flash("Post published.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="New post")


@bp.route("/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit(post_id: int):
    post = db.get_or_404(Post, post_id)
    if not post.can_edit(current_user):
        abort(403)
    form = PostForm(obj=post)
    form.set_categories(posts.list_categories())
    if form.validate_on_submit():
        posts.update_post(
            post,
            current_user,
            title=form.title.data,
            content=form.content.data,
            category_id=form.category_id.data,
        )
        flash("Post updated.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="Edit post")


@bp.post("/<int:post_id>/delete")
@login_required
def delete(post_id: int):
    posts.delete_post(db.get_or_404(Post, post_id), current_user)
    flash("Post deleted.", "success")
    return redirect(url_for("posts.index"))
