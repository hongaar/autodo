"""The receipt of the world: the papers autodo filed on its own, and the nightly backup
(change ``do-it-tell-me-after``, ACT-009). Mail and money lines come with those screens' parts."""

from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, Any

from autodo.archive import ActionRefused
from autodo.core.objects import ObjectStore
from autodo.ports.jobs import JobStatus

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    areas = {a["key"]: a for a in world["areas"]}
    ids = {a.name: a.id for a in instance.scopes.areas()}
    store = ObjectStore(instance.backend, instance.keys)
    made: set[tuple[int, str]] = set()
    for line in world["receipt"]:
        if line["code"] != "file_paper" or line["how"] != "own":
            continue
        area = ids[areas[line["area"]]["name"]]
        folder = line["folder"]
        if (area, folder) not in made:
            with suppress(ActionRefused):  # the papers part may have made it already
                instance.archive.create_folder(login, area, None, folder)
            made.add((area, folder))
        title = line["titles"][0]
        source = instance.scopes.add_item(f"user:{login}", area, "document", title, "user")
        content = f"%PDF-1.4 synthetic {title}".encode()
        done = instance.assistant.request(
            "archive.file",
            area,
            {
                "source_item": source,
                "file_key": f"world:{line['id']}",
                "filename": title,
                "mime": "application/pdf",
                "object_sha": store.put(content),
                "size": len(content),
                "fields": {"type": "letter", "title": title},
                "folder": folder,
            },
            line["reason"],
        )
        if done.result is None:
            raise RuntimeError(f"the world's paper {title} was not filed: {done.error}")
    with instance.store.session() as session:
        now = instance.clock()
        run = session.start_job_run("sync", "job:sync", instance.instance_id, None, now)
        session.finish_job_run(run, JobStatus.SUCCEEDED, "published", now)
