"""CLI entry point for xbox360mouse."""

from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path


def cmd_run(args: argparse.Namespace) -> None:
    from . import config as cfg
    from .controller import Controller
    from .mapper import Mapper
    from .modes import ModeManager

    config_path = Path(args.config) if args.config else None
    settings, modes = cfg.load(config_path)

    try:
        ctrl = Controller.open(args.device or None)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    mode_mgr = ModeManager(modes)
    mapper = Mapper(ctrl, mode_mgr, settings)

    print(f"xbox360mouse running — controller: {ctrl.name}")
    print(f"Mode: {mode_mgr.current.name}  |  Switch with: {settings.get('mode_switch_button', 'LB')}")
    print("Press Ctrl+C to stop.\n")

    try:
        asyncio.run(mapper.run())
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        mapper.close()


def cmd_monitor(args: argparse.Namespace) -> None:
    from rich.live import Live
    from rich.table import Table
    from rich.console import Console
    from rich import box
    import time

    from . import config as cfg
    from .controller import Controller, AXIS_MAP, BUTTON_MAP
    from .modes import ModeManager
    from evdev import ecodes

    config_path = Path(args.config) if args.config else None
    settings, modes = cfg.load(config_path)

    try:
        ctrl = Controller.open(args.device or None)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    mode_mgr = ModeManager(modes)
    console = Console()

    axis_state: dict[str, float] = {}
    button_state: dict[str, bool] = {}

    def make_table() -> Table:
        table = Table(box=box.ROUNDED, title=f"xbox360mouse monitor — Mode: [bold green]{mode_mgr.current.name}[/]")
        table.add_column("Input", style="cyan")
        table.add_column("Value", justify="right")
        table.add_column("Action (current mode)", style="dim")

        mode = mode_mgr.current
        for name, val in sorted(axis_state.items()):
            bar_len = int(abs(val) * 20)
            direction = "+" if val >= 0 else "-"
            bar = direction + "█" * bar_len + "░" * (20 - bar_len)
            action = mode.get_action(name) or mode.get_action(name.rsplit("_", 1)[0]) or "—"
            table.add_row(name, f"{bar} {val:+.2f}", action)

        for name, pressed in sorted(button_state.items()):
            state = "[bold green]PRESSED[/]" if pressed else "released"
            action = mode.get_action(name) or "—"
            table.add_row(name, state, action)

        return table

    async def run() -> None:
        with Live(make_table(), console=console, refresh_per_second=30) as live:
            async for name, value in ctrl.events():
                if name == settings.get("mode_switch_button", "LB") and value is True:
                    mode_mgr.next()

                if isinstance(value, float):
                    axis_state[name] = value
                elif isinstance(value, bool):
                    button_state[name] = value

                live.update(make_table())

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


def cmd_list_modes(args: argparse.Namespace) -> None:
    from . import config as cfg
    from rich.table import Table
    from rich.console import Console
    from rich import box

    config_path = Path(args.config) if args.config else None
    settings, modes = cfg.load(config_path)
    console = Console()

    for mode in modes:
        table = Table(box=box.SIMPLE, title=f"[bold]{mode.name}[/]")
        table.add_column("Input", style="cyan")
        table.add_column("Action")
        for input_name, action in mode.bindings.items():
            table.add_row(input_name, action)
        console.print(table)


def cmd_config(args: argparse.Namespace) -> None:
    from . import config as cfg

    config_path = Path(args.config) if args.config else cfg.CONFIG_PATH

    if not config_path.exists():
        written = cfg.write_default(config_path)
        print(f"Default config written to: {written}")
    else:
        print(f"Config path: {config_path}")

    editor = os.environ.get("EDITOR", "nano")
    subprocess.run([editor, str(config_path)])


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="xbox360mouse",
        description="Use an Xbox 360 controller as a configurable mouse/keyboard on Linux.",
    )
    parser.add_argument("--device", metavar="PATH", help="Path to controller input device (e.g. /dev/input/event8)")
    parser.add_argument("--config", metavar="PATH", help="Path to config YAML file")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run", help="Start the controller daemon")
    sub.add_parser("monitor", help="Live TUI showing controller state and mode")
    sub.add_parser("list-modes", help="Print all modes and their bindings")
    sub.add_parser("config", help="Open config file in $EDITOR (creates default if missing)")

    args = parser.parse_args()

    dispatch = {
        "run": cmd_run,
        "monitor": cmd_monitor,
        "list-modes": cmd_list_modes,
        "config": cmd_config,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
