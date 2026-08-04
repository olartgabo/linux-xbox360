"""Virtual mouse and keyboard devices created via uinput."""

from __future__ import annotations

import evdev
from evdev import UInput, ecodes


class VirtualMouse:
    def __init__(self) -> None:
        capabilities = {
            ecodes.EV_REL: [
                ecodes.REL_X,
                ecodes.REL_Y,
                ecodes.REL_WHEEL,
                ecodes.REL_HWHEEL,
            ],
            ecodes.EV_KEY: [
                ecodes.BTN_LEFT,
                ecodes.BTN_RIGHT,
                ecodes.BTN_MIDDLE,
            ],
        }
        self._ui = UInput(capabilities, name="xbox360mouse-virtual-mouse")

    def move(self, dx: int, dy: int) -> None:
        if dx != 0:
            self._ui.write(ecodes.EV_REL, ecodes.REL_X, dx)
        if dy != 0:
            self._ui.write(ecodes.EV_REL, ecodes.REL_Y, dy)
        if dx != 0 or dy != 0:
            self._ui.syn()

    def click(self, button: str, pressed: bool) -> None:
        btn_map = {
            "left": ecodes.BTN_LEFT,
            "right": ecodes.BTN_RIGHT,
            "middle": ecodes.BTN_MIDDLE,
        }
        code = btn_map.get(button.lower())
        if code is None:
            return
        self._ui.write(ecodes.EV_KEY, code, int(pressed))
        self._ui.syn()

    def scroll(self, dy: int = 0, dx: int = 0) -> None:
        if dy != 0:
            self._ui.write(ecodes.EV_REL, ecodes.REL_WHEEL, dy)
        if dx != 0:
            self._ui.write(ecodes.EV_REL, ecodes.REL_HWHEEL, dx)
        if dy != 0 or dx != 0:
            self._ui.syn()

    def close(self) -> None:
        self._ui.close()


class VirtualKeyboard:
    def __init__(self) -> None:
        # Build capability set from all KEY_* codes
        key_codes = [v for k, v in ecodes.KEY.items() if isinstance(v, int)]
        self._ui = UInput(
            {ecodes.EV_KEY: key_codes},
            name="xbox360mouse-virtual-keyboard",
        )

    def _resolve_key(self, name: str) -> int | None:
        """Resolve a key name like 'space', 'ctrl', 'a' to its evdev code."""
        upper = f"KEY_{name.upper()}"
        code = ecodes.ecodes.get(upper)
        if code is not None:
            return code
        # Try common aliases
        aliases = {
            "ctrl": ecodes.KEY_LEFTCTRL,
            "control": ecodes.KEY_LEFTCTRL,
            "lctrl": ecodes.KEY_LEFTCTRL,
            "rctrl": ecodes.KEY_RIGHTCTRL,
            "shift": ecodes.KEY_LEFTSHIFT,
            "lshift": ecodes.KEY_LEFTSHIFT,
            "rshift": ecodes.KEY_RIGHTSHIFT,
            "alt": ecodes.KEY_LEFTALT,
            "lalt": ecodes.KEY_LEFTALT,
            "ralt": ecodes.KEY_RIGHTALT,
            "super": ecodes.KEY_LEFTMETA,
            "win": ecodes.KEY_LEFTMETA,
            "meta": ecodes.KEY_LEFTMETA,
            "enter": ecodes.KEY_ENTER,
            "return": ecodes.KEY_ENTER,
            "esc": ecodes.KEY_ESC,
            "escape": ecodes.KEY_ESC,
            "tab": ecodes.KEY_TAB,
            "space": ecodes.KEY_SPACE,
            "backspace": ecodes.KEY_BACKSPACE,
            "delete": ecodes.KEY_DELETE,
            "up": ecodes.KEY_UP,
            "down": ecodes.KEY_DOWN,
            "left": ecodes.KEY_LEFT,
            "right": ecodes.KEY_RIGHT,
            "volumeup": ecodes.KEY_VOLUMEUP,
            "volumedown": ecodes.KEY_VOLUMEDOWN,
            "mute": ecodes.KEY_MUTE,
            "playpause": ecodes.KEY_PLAYPAUSE,
            "nextsong": ecodes.KEY_NEXTSONG,
            "previoussong": ecodes.KEY_PREVIOUSSONG,
        }
        return aliases.get(name.lower())

    def press_combo(self, keys: list[str], pressed: bool) -> None:
        """Press or release a list of keys (e.g. ['ctrl', 'c'])."""
        codes = [self._resolve_key(k) for k in keys]
        codes = [c for c in codes if c is not None]
        if not codes:
            return
        for code in codes:
            self._ui.write(ecodes.EV_KEY, code, int(pressed))
        self._ui.syn()

    def type_text(self, text: str) -> None:
        """Type a string character by character."""
        for char in text:
            code = self._resolve_key(char)
            if code is None:
                continue
            self._ui.write(ecodes.EV_KEY, code, 1)
            self._ui.write(ecodes.EV_KEY, code, 0)
        self._ui.syn()

    def close(self) -> None:
        self._ui.close()
