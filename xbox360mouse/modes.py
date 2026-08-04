"""User-defined mode system. Modes and bindings come entirely from config YAML."""

from dataclasses import dataclass, field


@dataclass
class Mode:
    name: str
    bindings: dict[str, str] = field(default_factory=dict)

    def get_action(self, input_name: str) -> str | None:
        """Return the action string for an input, or None if unbound."""
        return self.bindings.get(input_name)


class ModeManager:
    def __init__(self, modes: list[Mode]) -> None:
        if not modes:
            raise ValueError("At least one mode must be defined in config.")
        self._modes = modes
        self._index = 0

    @property
    def current(self) -> Mode:
        return self._modes[self._index]

    @property
    def all_modes(self) -> list[Mode]:
        return list(self._modes)

    def next(self) -> Mode:
        """Cycle to the next mode and return it."""
        self._index = (self._index + 1) % len(self._modes)
        return self.current

    def set_by_name(self, name: str) -> Mode:
        for i, mode in enumerate(self._modes):
            if mode.name.lower() == name.lower():
                self._index = i
                return self.current
        raise ValueError(f"No mode named '{name}'")
