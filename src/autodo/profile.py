"""A user's profile (USR-011): the name autodo calls them by and an optional picture.

The picture is cropped to the centre square and stored as a 256 by 256 pixel WebP in the encrypted
object store (VLT-003). The user setting ``profile.picture`` holds its sha256.
"""

from __future__ import annotations

import io
import warnings
from typing import TYPE_CHECKING

from PIL import Image, UnidentifiedImageError

from autodo.core.objects import ObjectIntegrityError, ObjectStore

if TYPE_CHECKING:
    from autodo.instance import Instance

PICTURE_KEY = "profile.picture"
PICTURE_MAX = 5 * 1024 * 1024
PICTURE_SIZE = 256
PICTURE_TYPE = "image/webp"
FORMATS = frozenset({"JPEG", "PNG", "WEBP"})
NAME_KEY = "you.name"
NAME_MAX = 64


class ProfileRefused(Exception):
    """A profile change was refused; the message is the API code (``bad_picture``, ``bad_name``)."""


def square(data: bytes) -> bytes:
    """``data`` as a 256 by 256 WebP, cropped to its centre square; refuse anything else."""
    if not data or len(data) > PICTURE_MAX:
        raise ProfileRefused("bad_picture")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as probe:
                if probe.format not in FORMATS:
                    raise ProfileRefused("bad_picture")
                probe.verify()
            with Image.open(io.BytesIO(data)) as image:
                image.load()
                picture = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Warning):
        raise ProfileRefused("bad_picture") from None
    side = min(picture.size)
    left = (picture.width - side) // 2
    top = (picture.height - side) // 2
    picture = picture.crop((left, top, left + side, top + side))
    picture = picture.resize((PICTURE_SIZE, PICTURE_SIZE), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    picture.save(out, "WEBP", quality=85)
    return out.getvalue()


class ProfileService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    def name(self, user: str) -> str:
        """What autodo calls ``user``: their ``you.name``, or the login name."""
        with self.instance.store.session() as session:
            return session.get_user_setting(user, NAME_KEY) or user

    def set_name(self, user: str, name: str) -> None:
        name = name.strip()
        if not name or len(name) > NAME_MAX:
            raise ProfileRefused("bad_name")
        with self.instance.store.session() as session:
            by = self.instance.attribution(f"user:{user}")
            session.set_user_setting(user, NAME_KEY, name, by)

    def has_picture(self, user: str) -> bool:
        with self.instance.store.session() as session:
            return session.get_user_setting(user, PICTURE_KEY) is not None

    def pictures(self) -> set[str]:
        """The users who have a picture."""
        with self.instance.store.session() as session:
            return {
                u.name
                for u in session.list_users()
                if session.get_user_setting(u.name, PICTURE_KEY) is not None
            }

    def picture(self, user: str) -> bytes | None:
        """``user``'s picture as WebP, or ``None`` when they have none (USR-011.c)."""
        with self.instance.store.session() as session:
            sha = session.get_user_setting(user, PICTURE_KEY)
        if sha is None:
            return None
        try:
            return self._objects().get(sha)
        except (ObjectIntegrityError, ValueError):
            return None

    def set_picture(self, user: str, data: bytes) -> None:
        """Store ``data`` as ``user``'s picture (USR-011.a); a bad file keeps the old one (.b)."""
        picture = square(data)
        sha = self._objects().put(picture)
        by = self.instance.attribution(f"user:{user}")
        with self.instance.store.session() as session:
            session.set_user_setting(user, PICTURE_KEY, sha, by)
            session.add_event(by, "picture-set", f"{user} set a profile picture", user)

    def remove_picture(self, user: str) -> None:
        by = self.instance.attribution(f"user:{user}")
        with self.instance.store.session() as session:
            if session.get_user_setting(user, PICTURE_KEY) is None:
                return
            session.delete_user_setting(user, PICTURE_KEY)
            session.add_event(by, "picture-removed", f"{user} removed the profile picture", user)
