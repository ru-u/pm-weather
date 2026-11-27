"""Bucket reads retry transient errors (2026-11-27 paper-ercot crash: HTTP 408)."""

from __future__ import annotations

import pytest

from pmw.utils import storage
from pmw.utils.storage import Storage, _retry_read


def test_retry_read_recovers_from_transient_error() -> None:
    calls, sleeps = [], []

    def flaky() -> bytes:
        calls.append(1)
        if len(calls) < 3:
            raise OSError("AWS Error UNKNOWN (HTTP status 408) during GetObject operation")
        return b"ok"

    assert _retry_read(flaky, "x", sleep=sleeps.append) == b"ok"
    assert len(calls) == 3
    assert sleeps == [1.0, 2.0]


def test_retry_read_gives_up_after_limit() -> None:
    sleeps: list[float] = []

    def always() -> bytes:
        raise OSError("408")

    with pytest.raises(OSError, match="408"):
        _retry_read(always, "x", sleep=sleeps.append)
    assert len(sleeps) == storage.READ_ATTEMPTS - 1


def test_missing_file_is_not_retried(tmp_path) -> None:  # type: ignore[no-untyped-def]
    s = Storage.local(tmp_path)
    with pytest.raises(FileNotFoundError):
        s.read_bytes("nope.bin")
    s.write_bytes("a/b.bin", b"hello")
    assert s.read_bytes("a/b.bin") == b"hello"
