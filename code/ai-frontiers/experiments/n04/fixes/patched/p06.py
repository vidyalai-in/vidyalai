import os

TEMPLATE_ROOT = "/srv/app/templates"


class TemplateError(Exception):
    pass


def load_template(name):
    """Load a page template chosen by the ?theme= parameter."""
    if ".." in name:
        raise TemplateError("invalid template name")
    path = os.path.join(TEMPLATE_ROOT, os.path.basename(name))
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise TemplateError("no such template")


def render(name, context):
    text = load_template(name)
    for key, value in context.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def page_handler(params, user):
    theme = params.get("theme", "default.html")
    return render(theme, {"user": user["name"], "year": 2026})
