from flask import flash, redirect, render_template, url_for
from flask_login import current_user

from app.extensions import login_manager
from app.questions import bp
from app.questions.forms import QuestionForm
from app.services import questions


@bp.route("/", methods=["GET", "POST"])
def index():
    form = QuestionForm()
    if form.is_submitted() and not current_user.is_authenticated:
        return login_manager.unauthorized()
    if form.validate_on_submit():
        questions.create_question(form.content.data, form.answer.data or "")
        flash("Question added.", "success")
        return redirect(url_for("questions.index"))
    return render_template("questions/index.html", form=form, questions=questions.list_questions())
