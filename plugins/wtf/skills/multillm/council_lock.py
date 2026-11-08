"""Persistent per-run advisory lock; released by the OS on close or process death."""
from contextlib import contextmanager
import os
from pathlib import Path
from council_transport import CouncilError

LOCK_NAME = ".council.lock"


def acquire(handle):
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, OSError) as error:
        raise CouncilError("checkpoint", "This checkpoint is already in use; wait for its active run to finish, then resume. No provider calls made.") from error
    except ImportError as error:
        raise CouncilError("checkpoint", "This platform has no supported advisory lock; refusing unsafe checkpoint access.") from error


@contextmanager
def run_lock(directory):
    if not directory:
        yield
        return
    path = Path(directory).resolve()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path / LOCK_NAME, flags, 0o600)
    with os.fdopen(descriptor, "r+b", buffering=0) as handle:
        # Windows byte-range locks require one byte. Never unlink this inode:
        # another process may already have opened it while waiting to acquire.
        if os.fstat(handle.fileno()).st_size == 0:
            handle.write(b"\0")
        acquire(handle)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            # Closing the descriptor releases a POSIX flock, including on crash.
