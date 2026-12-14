"""Archive folders for a test's setup, as filing would have made them (ARC-023).

People don't make folders by hand; filing does (ARC-007 to ARC-009). A test that needs folders
before anything is filed writes them straight into the store.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from autodo.core.archive.folders import Tree, parts

if TYPE_CHECKING:
    from autodo.instance import Instance


def make_folders(instance: Instance, scope_id: int, *paths: str) -> None:
    """Each path's folders, ``Bills / Energy``, made where they are missing."""
    with instance.store.session() as session:
        for path in paths:
            parent: int | None = None
            for name in parts(path):
                found = Tree(session.folders(scope_id), {}).sibling(parent, name)
                parent = (
                    found
                    if found is not None
                    else session.add_folder(
                        scope_id, parent, name, None, instance.attribution("user:alex")
                    )
                )


def folder_id(instance: Instance, scope_id: int, path: str) -> int:
    """The folder at ``path``, made first if it is missing."""
    make_folders(instance, scope_id, path)
    found = instance.archive.tree(scope_id).find(path)
    assert found is not None, path
    return found
