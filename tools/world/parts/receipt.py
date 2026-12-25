"""The receipt of the world's backup (change ``do-it-tell-me-after``, ACT-009). The papers
autodo filed on its own are filed by the Papers part; mail and money lines come with those
screens' parts."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from autodo.core.generations import PUBLISHED
from autodo.ports.jobs import JobStatus

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    with instance.store.session() as session:
        now = instance.clock()
        run = session.start_job_run("sync", "job:sync", instance.instance_id, None, now)
        session.finish_job_run(run, JobStatus.SUCCEEDED, f"{PUBLISHED} 1", now)
