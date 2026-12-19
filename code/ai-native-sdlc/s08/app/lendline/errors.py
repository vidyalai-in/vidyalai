class Problem(Exception):
    """An error the caller should see. app.py turns it into the standard JSON body."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def bad_request(message, code="bad_request"):
    return Problem(400, code, message)


def forbidden(message="You can't see or change this."):
    return Problem(403, "forbidden", message)


def not_found(kind, id_):
    return Problem(404, "not_found", f"No {kind} {id_}.")


def refused(code, message):
    """A valid request that a library rule turns down."""
    return Problem(409, code, message)
