"""Config loader — reads ~/.config/xbox360mouse/config.yaml and validates it."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .modes import Mode

DEFAULT_CONFIG: dict[str, Any] = {
    "global": {
        "dead_zone": 0.15,
        "polling_rate_hz": 120,
        "rumble_on_action": True,
        "rumble_strength": 0.4,
        "mode_switch_button": "LB",
        "acceleration_curve": "exponential",
        "exponent": 1.6,
        "sensitivity": 18,
    },
    "modes": [
        {
            "name": "Mouse",
            "bindings": {
                "left_stick": "mouse_move",
                "right_stick_y": "scroll vertical",
                "right_stick_x": "scroll horizontal",
                "RT": "mouse_click right",
                "LT": "mouse_click left",
                "RB": "mouse_click middle",
                "A": "mouse_click left",
                "B": "mouse_click right",
            },
        },
        {
            "name": "Media",
            "bindings": {
                "A": "key space",
                "B": "combo ctrl+w",
                "X": "combo ctrl+shift+tab",
                "Y": "combo ctrl+tab",
                "DPAD_UP": "key volumeup",
                "DPAD_DOWN": "key volumedown",
                "DPAD_LEFT": "key previoussong",
                "DPAD_RIGHT": "key nextsong",
                "left_stick_y": "scroll vertical",
                "RT": "combo super+l",
            },
        },
    ],
}

_CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser() / "xbox360mouse"
CONFIG_PATH = _CONFIG_DIR / "config.yaml"


def _deep_merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load(path: Path | None = None) -> tuple[dict[str, Any], list[Mode]]:
    """Load and validate config. Returns (global_settings, list[Mode])."""
    config_path = path or CONFIG_PATH

    raw: dict[str, Any] = {}
    if config_path.exists():
        with open(config_path) as f:
            raw = yaml.safe_load(f) or {}

    config = _deep_merge(DEFAULT_CONFIG, raw)
    settings: dict[str, Any] = config["global"]

    modes: list[Mode] = []
    for entry in config.get("modes", []):
        name = entry.get("name", "Unnamed")
        bindings = {str(k): str(v) for k, v in entry.get("bindings", {}).items()}
        modes.append(Mode(name=name, bindings=bindings))

    if not modes:
        raise ValueError("Config must define at least one mode.")

    return settings, modes


def write_default(path: Path | None = None) -> Path:
    """Write the default config to disk so the user can customize it."""
    config_path = path or CONFIG_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w") as f:
        yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)
    return config_path
