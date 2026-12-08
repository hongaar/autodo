"""The in-memory Drive API keeps every uploaded byte (#139).

The fake once parsed ``multipart/related`` uploads with the ``email`` parser, which folds a
trailing ``\\r`` of a binary body into the line break before the next boundary. About 1 upload in
256 lost its last byte, and cloud-sync tests failed now and then with ``InvalidTag`` on a manifest.
These tests drive the real Drive driver against the fake, so they use the client's own framing.
"""

from __future__ import annotations

import pytest

from tests.fixtures.cloud import google_folder
from tests.fixtures.fake_drive import FakeGoogle

ENDINGS = [bytes([last]) for last in range(256)] + [b"\r\n", b"\n\r", b"\r\r", b""]


@pytest.mark.parametrize("update", [False, True], ids=["create", "update"])
def test_uploads_round_trip_whatever_their_last_bytes(update: bool) -> None:
    folder = google_folder(FakeGoogle())
    for n, ending in enumerate(ENDINGS):
        name = f"object-{n:03d}"
        data = b"synthetic payload\r\n--boundary-lookalike\n" + ending
        if update:
            folder.put(name, b"first revision")
        folder.put(name, data)
        assert folder.get(name) == data, f"ending {ending!r} changed in transit"
