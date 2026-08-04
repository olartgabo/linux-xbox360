# xbox360mouse

Turn your Xbox 360 controller into a fully configurable mouse and keyboard on Linux — with haptic feedback, smooth acceleration, and user-defined modes.

Works on **both X11 and Wayland** via uinput (no display server dependency).

## Features

- **Smooth mouse movement** — exponential acceleration curves, configurable sensitivity
- **Fully user-defined modes** — define any number of modes in YAML (Mouse, Media, Gaming, etc.)
- **Haptic feedback** — rumble on button press using the controller's built-in force feedback
- **All action types** — mouse clicks, scrolling, key presses, key combos, text typing, shell commands
- **Live TUI monitor** — see real-time axis values, button states, and current mode
- **Hot-reloadable config** — edit `~/.config/xbox360mouse/config.yaml` and restart

## Requirements

- Linux with `xpad` kernel module (loaded automatically for Xbox 360 controllers)
- Python 3.10+
- User in the `input` group (or run with `sudo`)

```bash
sudo usermod -aG input $USER   # then log out and back in
sudo chmod a+rw /dev/uinput    # or add a udev rule (see below)
```

## Installation

```bash
git clone https://github.com/yourusername/linux-xbox360
cd linux-xbox360
pip install .
```

Or install dependencies manually and run directly:

```bash
pip install evdev pyyaml rich
python -m xbox360mouse run
```

## Usage

```bash
# Start the daemon
xbox360mouse run

# Live TUI — see axes, buttons, current mode
xbox360mouse monitor

# List all modes and bindings from your config
xbox360mouse list-modes

# Open config in $EDITOR (creates default config if missing)
xbox360mouse config
```

### Flags

```
--device /dev/input/eventX     Use a specific input device
--config /path/to/config.yaml  Use a custom config file
```

## Configuration

Copy the example config and customize it:

```bash
cp config.example.yaml ~/.config/xbox360mouse/config.yaml
```

Or let the tool create it:

```bash
xbox360mouse config
```

### Modes

Modes are fully defined in YAML — add, rename, or remove them freely.
The `mode_switch_button` (default: **LB**) cycles through all modes in order.

```yaml
global:
  sensitivity: 18
  dead_zone: 0.15
  acceleration_curve: exponential
  exponent: 1.6
  rumble_on_action: true
  mode_switch_button: LB

modes:
  - name: Mouse
    bindings:
      left_stick: mouse_move
      RT: mouse_click left
      LT: mouse_click right
      right_stick_y: scroll vertical

  - name: Media
    bindings:
      A: key space
      DPAD_UP: key volumeup
      DPAD_DOWN: key volumedown
      RT: combo super+l

  - name: MyCustomMode
    bindings:
      A: combo ctrl+c
      B: run "notify-send 'hello'"
      left_stick_y: scroll vertical
```

### Available Actions

| Action | Description |
|--------|-------------|
| `mouse_move` | Move cursor (left_stick only) |
| `mouse_click left\|right\|middle` | Mouse button |
| `scroll vertical\|horizontal` | Scroll |
| `key <name>` | Single key press (e.g. `key space`) |
| `combo <k+k+...>` | Key combination (e.g. `combo ctrl+shift+t`) |
| `type <text>` | Type literal text |
| `run <command>` | Shell command |
| `mode_switch` | Cycle to next mode |
| `rumble` | Vibrate controller |
| `none` | Disable this input |

### Input Names

| Category | Names |
|----------|-------|
| Sticks | `left_stick`, `left_stick_x`, `left_stick_y`, `right_stick_x`, `right_stick_y` |
| Triggers | `LT`, `RT` |
| Buttons | `A`, `B`, `X`, `Y`, `LB`, `RB`, `START`, `BACK`, `LS`, `RS`, `GUIDE` |
| D-Pad | `DPAD_UP`, `DPAD_DOWN`, `DPAD_LEFT`, `DPAD_RIGHT` |

## Permissions (udev rule)

To avoid needing `sudo`, create a udev rule:

```bash
echo 'KERNEL=="uinput", MODE="0660", GROUP="input"' | sudo tee /etc/udev/rules.d/99-uinput.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

## License

MIT
