"""Acceleration curve functions for analog stick to mouse movement mapping."""

import math
from typing import Literal

CurveType = Literal["linear", "exponential"]


def apply_dead_zone(value: float, dead_zone: float) -> float:
    """Zero out values within the dead zone and rescale the rest to [0, 1]."""
    if abs(value) < dead_zone:
        return 0.0
    sign = math.copysign(1, value)
    # Rescale so the output starts at 0 just outside the dead zone
    return sign * (abs(value) - dead_zone) / (1.0 - dead_zone)


def linear(value: float, sensitivity: float) -> float:
    return value * sensitivity


def exponential(value: float, sensitivity: float, exponent: float = 1.6) -> float:
    """Non-linear curve: slow near center, fast near edge. Feels like a real mouse."""
    return math.copysign(abs(value) ** exponent, value) * sensitivity


def apply_curve(
    value: float,
    *,
    curve: CurveType,
    sensitivity: float,
    exponent: float,
    dead_zone: float,
) -> float:
    value = apply_dead_zone(value, dead_zone)
    if value == 0.0:
        return 0.0
    if curve == "linear":
        return linear(value, sensitivity)
    return exponential(value, sensitivity, exponent)
