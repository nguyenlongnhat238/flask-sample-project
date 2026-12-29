from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length


class PostForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=150)])
    category_id = SelectField(
        "Category", coerce=lambda value: int(value) if value not in (None, "", "None") else None
    )
    content = TextAreaField("Content", validators=[DataRequired()])
    submit = SubmitField("Save")

    def set_categories(self, categories) -> None:
        self.category_id.choices = [("", "No category"), *((c.id, c.name) for c in categories)]
