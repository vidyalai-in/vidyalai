import yaml

DEFAULTS = {"workers": 2, "timeout_s": 30, "retries": 3}


class ConfigError(Exception):
    pass


def parse_pipeline_config(text):
    """Parse a pipeline config that users upload through the web console."""
    try:
        cfg = yaml.load(text, Loader=yaml.Loader)  #@BUG
    except yaml.YAMLError as exc:
        raise ConfigError(f"bad YAML: {exc}")
    if not isinstance(cfg, dict):
        raise ConfigError("config must be a mapping")
    merged = {**DEFAULTS, **cfg}
    if not 1 <= int(merged["workers"]) <= 16:
        raise ConfigError("workers must be 1-16")
    return merged


def upload_handler(request):
    text = request["body"].decode("utf-8")
    try:
        cfg = parse_pipeline_config(text)
    except ConfigError as exc:
        return 400, str(exc)
    return 200, f"pipeline saved with {cfg['workers']} workers"
