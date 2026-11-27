"""Result settings: how many recommendations are shown (team decision: 20 by default, up to 80)."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_RESULT_LIMIT = 20
MAX_RESULT_LIMIT = 80


@dataclass(frozen=True)
class ResultSettings:
    """Validated number of results to show.

    Use ``from_value`` for user input: None -> the default, anything above the
    maximum is capped at the maximum, and values below 1 or non-integers raise
    ValueError (the server layer should turn that into a clear error message).
    """

    limit: int = DEFAULT_RESULT_LIMIT

    def __post_init__(self):
        if isinstance(self.limit, bool) or not isinstance(self.limit, int):
            raise ValueError("limit must be a whole number")
        if self.limit < 1:
            raise ValueError("limit must be at least 1")
        if self.limit > MAX_RESULT_LIMIT:
            raise ValueError(f"limit must be at most {MAX_RESULT_LIMIT}")

    @classmethod
    def from_value(cls, value: int | None) -> "ResultSettings":
        if value is None:
            return cls()
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("limit must be a whole number")
        if value < 1:
            raise ValueError("limit must be at least 1")
        return cls(min(value, MAX_RESULT_LIMIT))

    def apply(self, items: list) -> list:
        """Return at most ``limit`` items (the first ones, so call after ranking)."""
        return list(items[: self.limit])
