"""Configuration management for LLMIDI."""

import json
import logging
from pathlib import Path

import typer

log = logging.getLogger(__name__)


def get_config_file() -> Path:
    """Get the path to the device configuration file."""
    app_dir = Path(typer.get_app_dir("llmidi"))
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir / "device_config.json"


def save_device_config(port_index: int, port_name: str):
    """Save the selected device configuration."""
    config_file = get_config_file()
    config = {
        "selected_device": {
            "port_index": port_index,
            "port_name": port_name,
        }
    }
    config_file.write_text(json.dumps(config, indent=2))
    log.debug(f"Saved device config to {config_file}")


def load_device_config() -> dict | None:
    """Load the saved device configuration."""
    config_file = get_config_file()
    if not config_file.exists():
        return None

    try:
        config = json.loads(config_file.read_text())
        return config.get("selected_device")
    except (json.JSONDecodeError, KeyError) as e:
        log.warning(f"Failed to load device config: {e}")
        return None
