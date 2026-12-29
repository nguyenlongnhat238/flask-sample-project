from flask import render_template

from app.main import bp
from app.services import posts


@bp.get("/")
def index():
    return render_template("index.html", posts=posts.list_posts(per_page=3).items)
