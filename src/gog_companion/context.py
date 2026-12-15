"""The bundle of settings, output and options every command works with."""

from __future__ import annotations

from dataclasses import dataclass

from gog_companion.console import Console
from gog_companion.paths import Settings


@dataclass
class Context:
    settings: Settings
    console: Console
    only: str = ""
    assume_yes: bool = False
    auto_fix: bool = False
    prog: str = "gog-companion"

    def matches_only(self, game_id: str, name: str) -> bool:
        """Whether a game passes ``--only`` (exact GOG id, or case-insensitive name substring)."""
        if not self.only:
            return True
        return game_id == self.only or self.only.casefold() in (name or "").casefold()
