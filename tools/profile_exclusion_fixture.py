"""Windows cooperative exclusion experiment in self-created temporary roots.

No production path argument, no authorization, no lock against gh or Desktop.
The marker file remains in place; only its first byte is locked by the OS.
"""
from __future__ import annotations

from contextlib import contextmanager
import errno
import multiprocessing as mp
import os
import pathlib
import stat
import tempfile

from catalog_index import require
from profile_plan import cross_identity, metadata, ordinary_root

TIMEOUT = 15
NAME = "fixture-exclusion.lock"


@contextmanager
def _try_lock(root):
    require(os.name == "nt", "EXCLUSION_WINDOWS_REQUIRED")
    import msvcrt

    root = ordinary_root(root)
    path = root / NAME
    info = metadata(path)
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and info.st_size == 1 and info.st_dev == metadata(root).st_dev,
            "EXCLUSION_MARKER")
    fd = os.open(path, os.O_RDWR | os.O_BINARY)
    locked = False
    try:
        require(cross_identity(os.fstat(fd)) == cross_identity(info)
                and cross_identity(metadata(path)) == cross_identity(info),
                "EXCLUSION_MARKER_CHANGED")
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            require(exc.errno == errno.EACCES, "EXCLUSION_LOCK_FAILURE")
        else:
            locked = True
        yield locked
    finally:
        try:
            if locked:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        finally:
            os.close(fd)


def _holder(root, ready, release):
    with _try_lock(pathlib.Path(root)) as acquired:
        require(acquired, "EXCLUSION_HOLDER")
        ready.set()
        require(release.wait(TIMEOUT * 7), "EXCLUSION_HOLDER_TIMEOUT")


def _probe(root, sender):
    try:
        with _try_lock(pathlib.Path(root)) as acquired:
            sender.send("ACQUIRED" if acquired else "DENIED")
    finally:
        sender.close()


def _finish(child):
    if child.is_alive():
        child.kill()
        child.join(TIMEOUT)
    require(not child.is_alive(), "EXCLUSION_CHILD_NOT_STOPPED")
    child.close()


def _fresh_probe(ctx, root):
    receiver, sender = ctx.Pipe(duplex=False)
    child = ctx.Process(target=_probe, args=(str(root), sender))
    child.start()
    sender.close()
    try:
        require(receiver.poll(TIMEOUT), "EXCLUSION_PROBE_TIMEOUT")
        outcome = receiver.recv()
        child.join(TIMEOUT)
        require(child.exitcode == 0 and outcome in ("ACQUIRED", "DENIED"),
                "EXCLUSION_PROBE_FAILED")
        return outcome
    finally:
        receiver.close()
        _finish(child)


def run_exclusion_fixture(*, terminate=False):
    """Prove a cooperating process is denied and OS releases on process exit."""
    require(os.name == "nt" and type(terminate) is bool, "EXCLUSION_INPUT")
    ctx = mp.get_context("spawn")
    with tempfile.TemporaryDirectory(prefix="tessera-exclusion-") as directory:
        root = pathlib.Path(directory).resolve()
        marker = root / NAME
        marker.write_bytes(b"L")
        original = metadata(marker)
        neighbor = root / "fixture-neighbor"
        neighbor.write_bytes(b"before")
        separate = root / "separate-root"
        separate.mkdir()
        (separate / NAME).write_bytes(b"L")
        separate_info = metadata(separate / NAME)
        ready, release = ctx.Event(), ctx.Event()
        child = ctx.Process(target=_holder, args=(str(root), ready, release))
        child.start()
        try:
            require(ready.wait(TIMEOUT) and child.is_alive(), "EXCLUSION_READY")
            require(_fresh_probe(ctx, root) == "DENIED" and child.is_alive(),
                    "EXCLUSION_CONTENTION")
            require(_fresh_probe(ctx, separate) == "ACQUIRED" and child.is_alive(),
                    "EXCLUSION_INDEPENDENT_SCOPE")
            require(_fresh_probe(ctx, root) == "DENIED" and child.is_alive(),
                    "EXCLUSION_REPEAT_CONTENTION")
            # Negative control: a process not using this lock can still write
            # another file. Do not equate updater exclusion with profile isolation.
            neighbor.write_bytes(b"uncoordinated")
            if terminate:
                child.kill()
            else:
                release.set()
            child.join(TIMEOUT)
            require(not child.is_alive() and child.exitcode is not None
                    and (child.exitcode != 0 if terminate else child.exitcode == 0),
                    "EXCLUSION_EXIT")
        finally:
            _finish(child)
        require(_fresh_probe(ctx, root) == "ACQUIRED", "EXCLUSION_NOT_RELEASED")
        require(marker.read_bytes() == b"L"
                and cross_identity(metadata(marker)) == cross_identity(original)
                and neighbor.read_bytes() == b"uncoordinated"
                and (separate / NAME).read_bytes() == b"L"
                and cross_identity(metadata(separate / NAME)) == cross_identity(separate_info),
                "EXCLUSION_FIXTURE_CHANGED")
        return {"status": "COOPERATIVE_EXCLUSION_FIXTURE_OBSERVED",
                "contender": "DENIED", "repeat_contender": "DENIED",
                "independent_scope": "ACQUIRED", "after_exit": "ACQUIRED",
                "exit_kind": "PROCESS_KILLED" if terminate else "NORMAL",
                "marker_preserved": True,
                "noncooperating_write": "OBSERVED",
                "profile_exclusive_access": "NOT_VERIFIED",
                "desktop_exclusion": "NOT_VERIFIED", "power_loss": "NOT_VERIFIED",
                "apply_authorized": False}
