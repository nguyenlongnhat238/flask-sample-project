from sqlalchemy import select

from app.extensions import db
from app.models import Question


def list_questions() -> list[Question]:
    return list(db.session.scalars(select(Question).order_by(Question.id.desc())))


def create_question(content: str, answer: str = "") -> Question:
    question = Question(content=content.strip(), answer=answer.strip())
    db.session.add(question)
    db.session.commit()
    return question
