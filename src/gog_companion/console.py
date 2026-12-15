"""Terminal output: colored, symbol-prefixed log lines mirrored to a plain log file.

Every ``info``/``success``/``warn``/``error`` call is echoed to the console
(colored when stdout is a TTY and ``NO_COLOR`` is unset) and appended to the
companion log (plain, timestamped), so a ``patch`` left running overnight is
fully auditable afterwards.
"""

from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO


class Style:
    def __init__(self, enabled: bool):
        def c(code: str) -> str:
            return f"\033[{code}m" if enabled else ""

        self.bold = c("1")
        self.dim = c("2")
        self.red = c("0;31")
        self.green = c("0;32")
        self.blue = c("0;34")
        self.cyan = c("0;36")
        self.magenta = c("0;35")
        self.gray = c("0;90")
        self.yellow = c("1;33")
        self.reset = c("0")


def _color_wanted(stream: TextIO) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty()


class Console:
    def __init__(
        self, log_file: Path | None = None, stream: TextIO | None = None, color: bool | None = None
    ):
        self.stream = stream or sys.stdout
        self.log_file = log_file
        self.s = Style(_color_wanted(self.stream) if color is None else color)

    # -- raw output -----------------------------------------------------------
    def print(self, text: str = "") -> None:
        print(text, file=self.stream, flush=True)

    def _to_file(self, level: str, msg: str) -> None:
        if self.log_file is None:
            return
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.log_file.open("a", encoding="utf-8") as fh:
                fh.write(f"{stamp} [{level}] {msg}\n")
        except OSError:
            pass  # logging must never take the tool down

    def _line(self, color: str, symbol: str, level: str, msg: str) -> None:
        s = self.s
        self.print(f"{color}{s.bold}{symbol}{s.reset} {msg}")
        self._to_file(level, msg)

    # -- leveled log lines ----------------------------------------------------
    def info(self, msg: str) -> None:
        self._line(self.s.blue, "→", "INFO", msg)

    def success(self, msg: str) -> None:
        self._line(self.s.green, "✔", "SUCCESS", msg)

    def warn(self, msg: str) -> None:
        self._line(self.s.yellow, "⚠", "WARN", msg)

    def error(self, msg: str) -> None:
        self._line(self.s.red, "✖", "ERROR", msg)

    # -- decoration -----------------------------------------------------------
    def width(self) -> int:
        return min(shutil.get_terminal_size((70, 20)).columns, 88)

    def hr(self, color: str | None = None) -> None:
        color = self.s.cyan if color is None else color
        self.print(f"{color}{'─' * self.width()}{self.s.reset}")

    def banner(self) -> None:
        s = self.s
        art = r"""
  ____  ___   ____    ____                                  _
 / ___|/ _ \ / ___|  / ___|___  _ __ ___  _ __   __ _ _ __ (_) ___  _ __
| |  _| | | | |  _  | |   / _ \| '_ ` _ \| '_ \ / _` | '_ \| |/ _ \| '_ \
| |_| | |_| | |_| | | |__| (_) | | | | | | |_) | (_| | | | | | (_) | | | |
 \____|\___/ \____|  \____\___/|_| |_| |_| .__/ \__,_|_| |_|_|\___/|_| |_|
                                         |_|"""
        self.print(f"{s.cyan}{s.bold}{art}{s.reset}")
        self.print(
            f"{s.dim}      The companion the Heroic Games Launcher doesn't ship with{s.reset}"
        )
        self.print()
