class ServiceError(Exception):
    """A business rule was broken. `status` is the HTTP code the API answers with."""

    status = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ConflictError(ServiceError):
    status = 409


class PermissionDeniedError(ServiceError):
    status = 403
