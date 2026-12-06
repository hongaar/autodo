"""Instance services are built once, also when several threads ask for them at once."""

from __future__ import annotations

import threading

from tests.fixtures.instance import Claimed


def test_services_built_once_across_threads(claimed: Claimed) -> None:
    instance = claimed.instance
    start = threading.Barrier(6)
    seen: list[object] = []
    errors: list[BaseException] = []

    def ask() -> None:
        start.wait()
        try:
            seen.append(instance.assistant)
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=ask) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len({id(s) for s in seen}) == 1
    assert instance.assistant is seen[0]
