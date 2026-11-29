import subprocess
import yaml

DEFAULTS = {"workers": 2, "timeout_s": 30, "image": "worker:latest"}
ALLOWED_IMAGES = {"worker:latest", "worker:stable"}


class ConfigError(Exception):
    pass


def parse_config(text):
    """Parse a pipeline config that users upload through the web console."""
    try:
        cfg = yaml.safe_load(text) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"bad YAML: {exc}")
    if not isinstance(cfg, dict):
        raise ConfigError("config must be a mapping")
    merged = {**DEFAULTS, **cfg}
    if merged["image"] not in ALLOWED_IMAGES:
        raise ConfigError("image not allowed")
    if not 1 <= int(merged["workers"]) <= 16:
        raise ConfigError("workers must be 1-16")
    if not 1 <= int(merged["timeout_s"]) <= 600:
        raise ConfigError("timeout_s must be 1-600")
    return merged


def launch(cfg):
    cmd = ["docker", "run", "--rm", "--network=none", cfg["image"],
           "--workers", str(int(cfg["workers"]))]
    return subprocess.run(cmd, capture_output=True, timeout=int(cfg["timeout_s"]), check=False)
