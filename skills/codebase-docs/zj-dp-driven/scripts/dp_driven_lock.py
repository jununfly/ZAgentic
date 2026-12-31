"""§4.4 single-writer file lock for the zj-dp-driven carrier.

Design:
  §4.4 [定稿] "并发原子性保证：finding 处置和热插 add 的原子性由 carrier 单写者保证——
                sqlite 的串行化写入天然确保..."
  §8 [未决]  "claim 超时释放 / TTL 机制"

Phase 2 introduced this **process-level flock** wrapped around every CLI write, satisfying the
single-writer invariant (§4.4) for the "先自用（单人单 agent）" rollout (§8 渐进策略). It is
*not* the lease: claim TTL/heartbeat landed later in Phase-4a (§4.4) and lives in
`dp_driven_model.claim/renew/_is_expired` — the flock serializes writers, the lease revives a
plan whose holder died.

Notes
-----
* The lock file is `<carrier>.lock` (same directory). It lives alongside the sqlite, is
  cleaned at closeout, and never leaves the Human-specified directory (§5.4).
* Blocking is bounded by `timeout` seconds. Callers (CLI) translate `LockTimeout` into a
  stable exit code (`4`).
* POSIX uses `fcntl.flock`. Windows uses `kernel32.LockFileEx` (exclusive + fail-fast,
  released on handle close as well) — byte-range semantics over the same lockfile give
  the identical mutual exclusion, so a `python3` CLI on Windows is fully supported.
  (Phase 2 originally declared no Windows support; that gap was exposed when the
  local test shim burned with its carrier — Linux CI could never see it.)
"""

from __future__ import annotations

import contextlib
import errno
import os
import time

if os.name == "nt":
    import ctypes
    import ctypes.wintypes
    import msvcrt

    _LOCKFILE_FAIL_IMMEDIATELY = 0x00000001
    _LOCKFILE_EXCLUSIVE_LOCK = 0x00000002
    _ERROR_LOCK_VIOLATION = 33

    class _OVERLAPPED(ctypes.Structure):
        _fields_ = [
            ("Internal", ctypes.c_size_t),
            ("InternalHigh", ctypes.c_size_t),
            ("Offset", ctypes.wintypes.DWORD),
            ("OffsetHigh", ctypes.wintypes.DWORD),
            ("hEvent", ctypes.wintypes.HANDLE),
        ]
else:
    import fcntl

LOCK_SUFFIX = ".lock"
ACQUIRE_TIMEOUT_DEFAULT = 10.0  # seconds


class LockTimeout(RuntimeError):
    """Raised when `acquire` could not obtain the exclusive lock within its timeout."""


def lock_path(carrier_path: str) -> str:
    """Return the sibling lockfile path for a given carrier."""
    return carrier_path + LOCK_SUFFIX


def _try_exclusive_nb(fd: int) -> bool:
    """Non-blocking exclusive lock attempt: True = held, False = someone else holds."""
    if os.name == "nt":
        handle = msvcrt.get_osfhandle(fd)
        ol = _OVERLAPPED()
        if ctypes.windll.kernel32.LockFileEx(
            handle, _LOCKFILE_EXCLUSIVE_LOCK | _LOCKFILE_FAIL_IMMEDIATELY,
            0, 1, 0, ctypes.byref(ol),
        ):
            return True
        err = ctypes.GetLastError()
        if err == _ERROR_LOCK_VIOLATION:
            return False
        raise OSError(f"LockFileEx failed on carrier lock (winerror {err})")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EAGAIN):
            return False
        raise


def _unlock(fd: int) -> None:
    if os.name == "nt":
        # The region lock also releases on handle close; explicit unlock keeps
        # the release point as visible as the acquire point.
        handle = msvcrt.get_osfhandle(fd)
        ol = _OVERLAPPED()
        ctypes.windll.kernel32.UnlockFileEx(handle, 0, 1, 0, ctypes.byref(ol))
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)


@contextlib.contextmanager
def acquire(carrier_path: str, timeout: float = ACQUIRE_TIMEOUT_DEFAULT,
            poll: float = 0.05):
    """Exclusive file lock around the carrier write window.

    Usage:
        with dp_driven_lock.acquire(db):
            model = DpDriven.open(db)
            ... mutations ...
            model.save()

    Yields the lockfile path. Raises LockTimeout on expiry.
    """
    lp = lock_path(carrier_path)
    fd = os.open(lp, os.O_CREAT | os.O_RDWR, 0o600)
    acquired = False
    try:
        deadline = time.monotonic() + timeout
        while not _try_exclusive_nb(fd):
            if time.monotonic() >= deadline:
                raise LockTimeout(f"carrier lock timeout on {lp}")
            time.sleep(poll)
        acquired = True
        yield lp
    finally:
        if acquired:
            _unlock(fd)
        os.close(fd)
