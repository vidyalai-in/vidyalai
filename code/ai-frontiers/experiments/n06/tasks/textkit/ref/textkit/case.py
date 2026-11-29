"""snake_case and camelCase."""
import re


def snake_to_camel(name):
    """Convert snake_case to camelCase.

    Split on "_" and drop empty parts. The first part is lower-cased; every
    later part gets its first character upper-cased and the rest lower-cased.

    >>> snake_to_camel("user_id_value")
    'userIdValue'
    >>> snake_to_camel("__HTTP_status_")
    'httpStatus'
    """
    parts = [p for p in name.split("_") if p]
    if not parts:
        return ""
    return parts[0].lower() + "".join(p[:1].upper() + p[1:].lower() for p in parts[1:])


def camel_to_snake(name):
    """Convert camelCase or PascalCase to snake_case.

    Insert "_" before an upper-case letter that follows a lower-case letter or
    a digit, and before an upper-case letter that is followed by a lower-case
    letter and preceded by another upper-case letter (so acronyms stay
    together). Then lower-case everything.

    >>> camel_to_snake("userIdValue")
    'user_id_value'
    >>> camel_to_snake("parseHTTPResponse")
    'parse_http_response'
    """
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()
