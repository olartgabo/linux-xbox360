"""Xbox 360 controller input reader and rumble (force feedback) controller."""

from __future__ import annotations

import asyncio
import struct
from pathlib import Path
from typing import AsyncIterator

import evdev
from evdev import InputDevice, ecodes

# Normalized axis range from evdev for Xbox 360 via xpad
_AXIS_MIN = -32768
_AXIS_MAX = 32767
_TRIGGER_MIN = 0
_TRIGGER_MAX = 255

# Map evdev axis codes → friendly names
AXIS_MAP: dict[int, str] = {
    ecodes.ABS_X: "left_stick_x",
    ecodes.ABS_Y: "left_stick_y",
    ecodes.ABS_RX: "right_stick_x",
    ecodes.ABS_RY: "right_stick_y",
    ecodes.ABS_Z: "LT",
    ecodes.ABS_RZ: "RT",
    ecodes.ABS_HAT0X: "DPAD_X",
    ecodes.ABS_HAT0Y: "DPAD_Y",
}

# Map evdev key codes → friendly names
BUTTON_MAP: dict[int, str] = {
    ecodes.BTN_A: "A",
    ecodes.BTN_B: "B",
    ecodes.BTN_X: "X",
    ecodes.BTN_Y: "Y",
    ecodes.BTN_TL: "LB",
    ecodes.BTN_TR: "RB",
    ecodes.BTN_SELECT: "BACK",
    ecodes.BTN_START: "START",
    ecodes.BTN_THUMBL: "LS",
    ecodes.BTN_THUMBR: "RS",
    ecodes.BTN_MODE: "GUIDE",
}


def _normalize_axis(code: int, raw: int) -> float:
    if code in (ecodes.ABS_Z, ecodes.ABS_RZ):
        return raw / _TRIGGER_MAX
    return raw / _AXIS_MAX if raw >= 0 else raw / abs(_AXIS_MIN)


def find_xbox_device() -> InputDevice | None:
    """Auto-detect the first Xbox 360 / Xbox controller."""
    for path in evdev.list_devices():
        try:
            dev = InputDevice(path)
            name = dev.name.lower()
            if "xbox" in name or "x-box" in name or "microsoft" in name:
                return dev
        except Exception:
            continue
    return None


class Controller:
    def __init__(self, device: InputDevice) -> None:
        self._dev = device
        self._ff_id: int | None = None

    @classmethod
    def open(cls, path: str | None = None) -> "Controller":
        if path:
            dev = InputDevice(path)
        else:
            dev = find_xbox_device()
            if dev is None:
                raise RuntimeError("No Xbox controller found. Is xpad loaded?")
        return cls(dev)

    @property
    def name(self) -> str:
        return self._dev.name

    @property
    def path(self) -> str:
        return self._dev.path

    def rumble(self, strong: float = 0.5, weak: float = 0.5, duration_ms: int = 100) -> None:
        """Trigger force feedback. strong/weak are 0.0–1.0."""
        try:
            effect = evdev.ff.Effect(
                ecodes.FF_RUMBLE, -1, 0,
                evdev.ff.Trigger(0, 0),
                evdev.ff.Replay(duration_ms, 0),
                evdev.ff.EffectType(
                    ff_rumble_effect=evdev.ff.Rumble(
                        strong_magnitude=int(strong * 0xFFFF),
                        weak_magnitude=int(weak * 0xFFFF),
                    )
                ),
            )
            self._ff_id = self._dev.upload_effect(effect)
            self._dev.write(ecodes.EV_FF, self._ff_id, 1)
        except Exception:
            pass  # Silently skip if FF not available

    async def events(self) -> AsyncIterator[tuple[str, float | bool]]:
        """
        Async iterator yielding (input_name, value) tuples.
        - Axes yield float in [-1.0, 1.0] (triggers: [0.0, 1.0])
        - Buttons yield True (pressed) or False (released)
        - DPAD yields named events: DPAD_UP/DOWN/LEFT/RIGHT with True/False
        """
        async for event in self._dev.async_read_loop():
            if event.type == ecodes.EV_ABS:
                name = AXIS_MAP.get(event.code)
                if name is None:
                    continue
                if event.code == ecodes.ABS_HAT0Y:
                    if event.value == -1:
                        yield "DPAD_UP", True
                    elif event.value == 1:
                        yield "DPAD_DOWN", True
                    else:
                        yield "DPAD_UP", False
                        yield "DPAD_DOWN", False
                elif event.code == ecodes.ABS_HAT0X:
                    if event.value == -1:
                        yield "DPAD_LEFT", True
                    elif event.value == 1:
                        yield "DPAD_RIGHT", True
                    else:
                        yield "DPAD_LEFT", False
                        yield "DPAD_RIGHT", False
                else:
                    yield name, _normalize_axis(event.code, event.value)
            elif event.type == ecodes.EV_KEY:
                name = BUTTON_MAP.get(event.code)
                if name is None:
                    continue
                # value: 1 = pressed, 0 = released, 2 = repeat
                if event.value in (0, 1):
                    yield name, bool(event.value)
