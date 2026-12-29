from marshmallow import Schema, fields, validate


class TrimmedString(fields.String):
    """Drops the outer spaces first, so that a blank value fails the length check."""

    def _deserialize(self, value, attr, data, **kwargs):
        return super()._deserialize(value, attr, data, **kwargs).strip()


class UserSchema(Schema):
    id = fields.Integer(dump_only=True)
    email = fields.Email(dump_only=True)
    name = fields.String(dump_only=True)
    is_admin = fields.Boolean(dump_only=True)


class AuthorSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String(dump_only=True)


class RegisterSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=254))
    name = TrimmedString(required=True, validate=validate.Length(min=1, max=100))
    password = fields.String(
        required=True, load_only=True, validate=validate.Length(min=8, max=128)
    )


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class TokenSchema(Schema):
    access_token = fields.String(dump_only=True)
    refresh_token = fields.String(dump_only=True)
    token_type = fields.Constant("Bearer", dump_only=True)


class AccessTokenSchema(Schema):
    access_token = fields.String(dump_only=True)
    token_type = fields.Constant("Bearer", dump_only=True)


class CategorySchema(Schema):
    id = fields.Integer(dump_only=True)
    name = TrimmedString(required=True, validate=validate.Length(min=1, max=80))
    slug = fields.String(dump_only=True)


class PostSchema(Schema):
    id = fields.Integer(dump_only=True)
    title = TrimmedString(required=True, validate=validate.Length(min=1, max=150))
    content = TrimmedString(required=True, validate=validate.Length(min=1))
    category_id = fields.Integer(load_only=True, allow_none=True)
    category = fields.Nested(CategorySchema, dump_only=True, allow_none=True)
    author = fields.Nested(AuthorSchema, dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class PostUpdateSchema(PostSchema):
    """Used with `partial=True`: every field is optional."""


class PostQuerySchema(Schema):
    q = TrimmedString(load_default="", metadata={"description": "Search in title and content"})
    category = fields.String(load_default="", metadata={"description": "Category slug"})
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    page_size = fields.Integer(load_default=10, validate=validate.Range(min=1, max=100))


class PostPageSchema(Schema):
    items = fields.List(fields.Nested(PostSchema))
    page = fields.Integer()
    pages = fields.Integer()
    total = fields.Integer()


class QuestionSchema(Schema):
    id = fields.Integer(dump_only=True)
    content = TrimmedString(required=True, validate=validate.Length(min=1, max=2000))
    answer = TrimmedString(load_default="", validate=validate.Length(max=5000))
    created_at = fields.DateTime(dump_only=True)
