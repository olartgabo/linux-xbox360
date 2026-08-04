"""Action executor — dispatches action strings from config to virtual devices."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .controller import Controller
    from .modes import ModeManager
    from .virtual_devices import VirtualKeyboard, VirtualMouse


class ActionExecutor:
    def __init__(
        self,
        mouse: "VirtualMouse",
        keyboard: "VirtualKeyboard",
        controller: "Controller",
        mode_manager: "ModeManager",
        rumble_on_action: bool = True,
        rumble_strength: float = 0.4,
    ) -> None:
        self._mouse = mouse
        self._keyboard = keyboard
        self._controller = controller
        self._modes = mode_manager
        self._rumble_on_action = rumble_on_action
        self._rumble_strength = rumble_strength

    def _maybe_rumble(self) -> None:
        if self._rumble_on_action:
            self._controller.rumble(
                strong=self._rumble_strength * 0.5,
                weak=self._rumble_strength,
                duration_ms=60,
            )

    def execute_button(self, action: str, pressed: bool) -> None:
        """Execute an action triggered by a button press/release."""
        parts = action.strip().split(None, 1)
        verb = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if verb == "none":
            return

        if verb == "mouse_click":
            button = arg or "left"
            self._mouse.click(button, pressed)
            if pressed:
                self._maybe_rumble()

        elif verb == "scroll":
            direction = arg.lower()
            if pressed:
                if direction == "vertical":
                    self._mouse.scroll(dy=-3)
                elif direction == "horizontal":
                    self._mouse.scroll(dx=3)

        elif verb == "key":
            keys = [arg]
            self._keyboard.press_combo(keys, pressed)
            if pressed:
                self._maybe_rumble()

        elif verb == "combo":
            keys = [k.strip() for k in arg.split("+")]
            self._keyboard.press_combo(keys, pressed)
            if pressed:
                self._maybe_rumble()

        elif verb == "type":
            if pressed:
                self._keyboard.type_text(arg)
                self._maybe_rumble()

        elif verb == "run":
            if pressed:
                subprocess.Popen(arg, shell=True)
                self._maybe_rumble()

        elif verb == "mode_switch":
            if pressed:
                self._modes.next()
                self._maybe_rumble()

        elif verb == "rumble":
            if pressed:
                self._controller.rumble(
                    strong=self._rumble_strength,
                    weak=self._rumble_strength,
                    duration_ms=120,
                )

    def execute_axis(self, action: str, value: float, dx: float, dy: float) -> None:
        """
        Execute an action triggered by an axis value.
        dx/dy are pre-computed movement deltas from the mapper.
        """
        parts = action.strip().split(None, 1)
        verb = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if verb == "mouse_move":
            self._mouse.move(int(dx), int(dy))

        elif verb == "scroll":
            direction = arg.lower()
            scroll_speed = int(value * 5)
            if direction == "vertical":
                self._mouse.scroll(dy=-scroll_speed)
            elif direction == "horizontal":
                self._mouse.scroll(dx=scroll_speed)
