"""Central event loop: reads controller events and dispatches to ActionExecutor."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from .acceleration import apply_curve
from .actions import ActionExecutor
from .controller import Controller
from .modes import ModeManager
from .virtual_devices import VirtualKeyboard, VirtualMouse


class Mapper:
    def __init__(
        self,
        controller: Controller,
        mode_manager: ModeManager,
        settings: dict[str, Any],
    ) -> None:
        self._ctrl = controller
        self._modes = mode_manager
        self._settings = settings

        self._mouse = VirtualMouse()
        self._keyboard = VirtualKeyboard()
        self._executor = ActionExecutor(
            mouse=self._mouse,
            keyboard=self._keyboard,
            controller=self._ctrl,
            mode_manager=self._modes,
            rumble_on_action=settings.get("rumble_on_action", True),
            rumble_strength=settings.get("rumble_strength", 0.4),
        )

        # Sub-pixel accumulator for smooth movement
        self._accum_x = 0.0
        self._accum_y = 0.0

        # Current axis values (for continuous movement polling)
        self._axis: dict[str, float] = {
            "left_stick_x": 0.0,
            "left_stick_y": 0.0,
            "right_stick_x": 0.0,
            "right_stick_y": 0.0,
            "LT": 0.0,
            "RT": 0.0,
        }

        self._mode_switch_button = settings.get("mode_switch_button", "LB")
        self._poll_interval = 1.0 / settings.get("polling_rate_hz", 120)

    def _curve(self, value: float) -> float:
        return apply_curve(
            value,
            curve=self._settings.get("acceleration_curve", "exponential"),
            sensitivity=self._settings.get("sensitivity", 18),
            exponent=self._settings.get("exponent", 1.6),
            dead_zone=self._settings.get("dead_zone", 0.15),
        )

    async def _motion_loop(self) -> None:
        """Continuously apply axis values to produce smooth mouse movement."""
        while True:
            mode = self._modes.current
            lx = self._axis["left_stick_x"]
            ly = self._axis["left_stick_y"]
            rx = self._axis["right_stick_x"]
            ry = self._axis["right_stick_y"]

            # Compute movement for left_stick (combined x+y → mouse_move)
            action = mode.get_action("left_stick")
            if action and "mouse_move" in action:
                dx = self._curve(lx)
                dy = self._curve(ly)
                self._accum_x += dx
                self._accum_y += dy
                int_x = int(self._accum_x)
                int_y = int(self._accum_y)
                if int_x != 0 or int_y != 0:
                    self._mouse.move(int_x, int_y)
                    self._accum_x -= int_x
                    self._accum_y -= int_y

            # Per-axis actions (scroll, etc.) for individual stick axes
            for axis_name, value in [
                ("left_stick_x", lx),
                ("left_stick_y", ly),
                ("right_stick_x", rx),
                ("right_stick_y", ry),
            ]:
                axis_action = mode.get_action(axis_name)
                if axis_action and abs(value) > self._settings.get("dead_zone", 0.15):
                    curved = self._curve(value)
                    self._executor.execute_axis(axis_action, value, curved, curved)

            await asyncio.sleep(self._poll_interval)

    async def _event_loop(self) -> None:
        """Process discrete button and trigger events."""
        async for name, value in self._ctrl.events():
            # Always handle mode switch first regardless of mode
            if isinstance(value, bool) and name == self._mode_switch_button:
                if value:  # pressed
                    new_mode = self._modes.next()
                    self._ctrl.rumble(strong=0.2, weak=0.6, duration_ms=80)
                continue

            if isinstance(value, float):
                # Store axis value for motion loop
                if name in self._axis:
                    self._axis[name] = value
                else:
                    # Single-axis action (LT, RT as buttons)
                    mode = self._modes.current
                    action = mode.get_action(name)
                    if action:
                        pressed = value > 0.5
                        was_pressed = self._axis.get(f"_btn_{name}", False)
                        if pressed != was_pressed:
                            self._axis[f"_btn_{name}"] = pressed
                            self._executor.execute_button(action, pressed)
            elif isinstance(value, bool):
                mode = self._modes.current
                action = mode.get_action(name)
                if action:
                    self._executor.execute_button(action, value)

    async def run(self) -> None:
        await asyncio.gather(
            self._motion_loop(),
            self._event_loop(),
        )

    def close(self) -> None:
        self._mouse.close()
        self._keyboard.close()
