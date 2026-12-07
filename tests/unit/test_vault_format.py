"""The vault format is fixed: known-answer values for its constants (VLT-007).

If one of these tests fails, the vault format changed. From v1.0.0 that needs a new format version
with a migration, never an edit of the recorded values below.
"""

from __future__ import annotations

import hashlib

import pytest

from autodo.core.vault import PURPOSES, KdfParams, Slot, WrongSecret, purpose_key, unwrap

DATA_KEY = bytes(range(32))
"""A fixed, obviously synthetic data key."""

PURPOSE_DIGESTS = {
    "db": "133698d4149f9e30bdbe27ad3fcbe1ba",
    "objects": "63d276821336934ab33685963744e743",
    "names": "f651cf3d05748b508b8fb11c013b1a96",
    "cloud": "262ccce316bd31cfb9a5c29633f71ba9",
}
"""The first 128 bits of SHA-256 of each purpose key derived from DATA_KEY."""

SECRET = b"correct horse battery staple"
FAST = KdfParams(time_cost=1, memory_kib=8, parallelism=1)
RECORDED_SLOT = Slot(
    id="user:alex",
    user="alex",
    salt=b"\x11" * 16,
    kdf=FAST,
    nonce=b"\x22" * 12,
    wrapped=bytes.fromhex(
        "8a205a25b06e74364375598f498f72dcbd3a47ff3c272e2182453a8b"
        "4bd136abb30da282e33a2830eb1d5c9f004c3a94"
    ),
)


@pytest.mark.spec("VLT-007.a")
def test_purpose_keys_from_a_known_data_key() -> None:
    assert set(PURPOSES) == set(PURPOSE_DIGESTS)
    assert "restic" not in PURPOSES  # no restic key is derived any more
    for purpose in PURPOSES:
        digest = hashlib.sha256(purpose_key(DATA_KEY, purpose)).hexdigest()[:32]
        assert digest == PURPOSE_DIGESTS[purpose], purpose


@pytest.mark.spec("VLT-007.b")
def test_a_recorded_slot_unwraps() -> None:
    assert unwrap("v-test", RECORDED_SLOT, SECRET) == DATA_KEY

    with pytest.raises(WrongSecret):
        unwrap("v-other", RECORDED_SLOT, SECRET)
    moved = Slot("user:sam", "sam", *(
        RECORDED_SLOT.salt, RECORDED_SLOT.kdf, RECORDED_SLOT.nonce, RECORDED_SLOT.wrapped
    ))  # fmt: skip
    with pytest.raises(WrongSecret):
        unwrap("v-test", moved, SECRET)
