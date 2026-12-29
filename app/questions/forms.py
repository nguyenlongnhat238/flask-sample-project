from flask_wtf import FlaskForm
from wtforms import SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length


class QuestionForm(FlaskForm):
    content = TextAreaField("Question", validators=[DataRequired(), Length(max=2000)])
    answer = TextAreaField("Answer", validators=[Length(max=5000)])
    submit = SubmitField("Add question")
