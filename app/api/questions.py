from flask.views import MethodView
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint

from app.api.auth import BEARER
from app.api.schemas import QuestionSchema
from app.services import questions

blp = Blueprint(
    "api_questions", __name__, url_prefix="/api/v1/questions", description="Questions and answers"
)


@blp.route("")
class QuestionList(MethodView):
    @blp.response(200, QuestionSchema(many=True))
    def get(self):
        return questions.list_questions()

    @jwt_required()
    @blp.doc(security=BEARER)
    @blp.arguments(QuestionSchema)
    @blp.response(201, QuestionSchema)
    def post(self, data):
        return questions.create_question(**data)
