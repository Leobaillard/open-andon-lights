import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def load_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path or DEFAULT_CONFIG_PATH
    if not config_path.exists():
        logger.warning(f"Config file not found: {config_path}. Using defaults.")
        return _defaults()
    with open(config_path) as f:
        data = yaml.safe_load(f) or {}
    logger.info(f"Loaded config from {config_path}")
    return _merge_defaults(data)


def _defaults() -> dict[str, Any]:
    return {
        "serial": {"port": "/dev/ttyUSB0", "baudrate": 115200},
        "server": {"host": "0.0.0.0", "port": 8081},
        "default_module": None,
        "llama_cpp": {"server_url": "http://127.0.0.1:8080", "poll_interval": 1.0},
    }


def _merge_defaults(data: dict[str, Any], defaults: dict[str, Any] | None = None) -> dict[str, Any]:
    if defaults is None:
        defaults = _defaults()
    for key, val in defaults.items():
        if key not in data:
            data[key] = val
        elif isinstance(val, dict) and isinstance(data.get(key), dict):
            data[key] = _merge_defaults(data[key], val)
    return data


def save_config(path: Path | None = None, data: dict[str, Any] | None = None) -> None:
    """Save config dict to YAML file. If data is None, saves a minimal config (non-default values only)."""
    config_path = path or DEFAULT_CONFIG_PATH
    if data is None:
        data = {}
    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)
    logger.info(f"Saved config to {config_path}")
