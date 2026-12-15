"""Single-instance lock.

``scan``/``verify``/``patch``/``doctor``/``all`` read-modify-write the registry
and can grab the same Wine prefix and the shared winetricks download cache, so
a second instance refuses to start instead of silently racing.

The bash version leaked this lock (field note #15): ``flock`` is held by the
open file description, every wine/winetricks child inherited the fd, and a
single long-lived child (``services.exe``, ``vc_redist``'s elevated helper)
pinned it forever. Python opens file descriptors non-inheritable by default
(PEP 446) and ``subprocess`` closes every other fd on exec, so that whole bug
class cannot happen here.
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path


class AlreadyRunning(RuntimeError):
    pass


class InstanceLock:
    def __init__(self, path: Path):
        self.path = path
        self._fd: int | None = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_CLOEXEC, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            raise AlreadyRunning(str(self.path)) from None
        self._fd = fd

    def release(self) -> None:
        if self._fd is not None:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)
            self._fd = None

    def __enter__(self) -> InstanceLock:
        self.acquire()
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()
