"""Updating from the web interface: the note between the app and the host (CTR-011), and what
This installation and Today offer (REL-022, REL-024 to REL-026). autodo.now is a recording stand-in;
every version is synthetic."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from autodo.adapters.container.layout import ContainerLayout
from autodo.adapters.web.api.contracts.office import Installation
from autodo.adapters.web.api.contracts.today import Today
from autodo.cli import main
from autodo.instance import Instance
from autodo.release_check import JOB
from autodo.runtime import update_wanted
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.releases import Network, feed, releases_json
from tests.fixtures.scopes import line
from tests.fixtures.site import Site, make_site

LAPTOP, NAS = "localhost", "192.168.1.20"


@dataclass
class Up:
    site: Site
    network: Network

    @property
    def instance(self) -> Instance:
        return self.site.instance

    @property
    def layout(self) -> ContainerLayout:
        return replace(ContainerLayout.from_env({}), state=self.instance.paths.root)

    def asks(self) -> int:
        """What the task on the host does every night."""
        return update_wanted(self.layout, None, self.site.clock)

    def newer(self, *versions: str) -> None:
        self.network.serve(releases_json(*versions))
        self.instance.run_job(JOB, started_by="user:alex")

    def restart(self) -> Instance:
        """The same state in a new process: locked."""
        self.instance.close()
        self.site.instance = Instance(
            self.instance.paths.root, self.site.clock, self.instance.options
        )
        return self.site.instance

    def linked(self) -> None:
        """Started by a launcher that registered its link."""
        self.instance.options = replace(self.instance.options, update_link=True)

    def client(self, name: str = "alex") -> Any:
        return self.site.logged_in(name)

    def version(self, client: Any, host: str) -> dict[str, Any]:
        found = client.get("/api/office/installation", headers={"Host": host}).json()
        return Installation.model_validate(found).version.model_dump()["update"]

    def today(self, client: Any, host: str = NAS) -> Today:
        return Today.model_validate(client.get("/api/today", headers={"Host": host}).json())


def put(client: Any, path: str, body: object, host: str = NAS) -> Any:
    return client.put(path, json=body, headers={"Host": host, "Origin": f"https://{host}"})


@pytest.fixture
def up(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Up]:
    monkeypatch.setattr("autodo.__version__", "1.1.0")
    network = Network().serve(releases_json("1.2.0"))
    claimed = claim(tmp_path / "state", release_feed=feed(network))
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    found = Up(make_site(claimed.instance, claimed.clock), network)
    found.instance.release_check.set_enabled("alex", True)
    found.newer("1.2.0")
    yield found
    found.instance.close()


# ── the task on the host asks (CTR-011) ─────────────────────────────────────
@pytest.mark.spec("CTR-011.a")
def test_asked_while_locked(up: Up, capsys: pytest.CaptureFixture[str]) -> None:
    up.asks()
    up.instance.release_check.want("alex", NAS)
    up.site.clock.advance(hours=20)
    locked = up.restart()
    assert not locked.unlocked
    capsys.readouterr()
    assert up.asks() == 0
    said = capsys.readouterr().out
    assert said == "an update is wanted\n" and "1.2" not in said
    note = locked.update_note.load()
    assert note.asked_at == up.site.clock.now
    assert "alex" not in locked.paths.update_file.read_text(encoding="utf-8")


@pytest.mark.spec("CTR-011.b")
def test_nothing_asked(up: Up) -> None:
    assert up.asks() == 1
    assert up.instance.update_note.load().asked_at == up.site.clock.now


def test_a_broken_note_wants_nothing(up: Up) -> None:
    up.instance.paths.update_file.write_text("[", encoding="ascii")
    assert up.asks() == 1


@pytest.mark.spec("CTR-011.c")
def test_the_command(up: Up, monkeypatch: pytest.MonkeyPatch) -> None:
    layout = up.layout
    monkeypatch.setattr(ContainerLayout, "from_env", lambda *_: layout)
    up.asks()
    up.instance.release_check.want("alex", NAS)
    assert main(["update-wanted"]) == 0
    assert main(["update-wanted", "--went-back", "1.2.0"]) == 0
    assert main(["update-wanted"]) == 1
    assert up.instance.update_note.load().went_back == "1.2.0"
    with pytest.raises(SystemExit) as refused:
        main(["update-wanted", "--went-back", "newest"])
    assert refused.value.code == 2


# ── the launcher's link (REL-025) ───────────────────────────────────────────
@pytest.mark.spec("REL-025.a", "REL-025.c", "REL-022.a")
def test_the_link_only_on_that_computer(up: Up) -> None:
    client = up.client()
    assert up.version(client, LAPTOP)["way"] == "steps"  # no launcher link
    up.linked()
    assert up.version(client, LAPTOP)["way"] == "link"
    away = up.version(client, NAS)
    assert (away["version"], away["way"]) == ("1.2.0", "steps")
    here = up.today(client, LAPTOP).update
    assert here is not None and here.way == "link"


# ── tonight (REL-026) ───────────────────────────────────────────────────────
@pytest.mark.spec("REL-026.a", "REL-026.b")
def test_asked_for_tonight_and_taken_back(up: Up) -> None:
    alex, sam = up.client(), up.client("sam")
    up.asks()
    up.site.clock.advance(minutes=5)
    assert up.version(alex, NAS)["way"] == "tonight"
    assert put(alex, "/api/office/installation/update", {"on": True}).status_code == 200
    assert up.version(sam, NAS)["wanted"] and up.today(sam).update is None
    assert up.asks() == 0
    assert put(sam, "/api/office/installation/update", {"on": False}).status_code == 200
    found = up.version(alex, NAS)
    assert (found["way"], found["wanted"]) == ("tonight", False)
    assert up.asks() == 1
    with up.instance.store.session() as session:
        events = [(e.actor, line(e)) for e in session.list_events(0, 200)]
    assert ("user:alex", "update.wanted version=1.2.0") in events
    assert ("user:sam", "update.not_wanted") in events


@pytest.mark.spec("REL-026.c")
def test_only_while_a_task_looks(up: Up) -> None:
    client = up.client()
    assert up.version(client, NAS)["way"] == "steps"
    refused = put(client, "/api/office/installation/update", {"on": True})
    assert refused.status_code == 409 and up.asks() == 1
    up.site.clock.now += timedelta(hours=48)
    assert up.instance.release_check.update(NAS).way == "tonight"  # type: ignore[union-attr]
    up.site.clock.now += timedelta(hours=1)
    assert up.instance.release_check.update(NAS).way == "steps"  # type: ignore[union-attr]


def test_no_longer_wanted_once_it_runs(up: Up, monkeypatch: pytest.MonkeyPatch) -> None:
    up.asks()
    up.instance.release_check.want("alex", NAS)
    monkeypatch.setattr("autodo.__version__", "1.2.0")
    assert up.asks() == 1
    assert up.instance.release_check.update(NAS) is None


@pytest.mark.spec("REL-026.d")
def test_it_did_not_start(up: Up) -> None:
    client = up.client()
    up.asks()
    up.instance.release_check.want("alex", NAS)
    update_wanted(up.layout, "1.2.0", up.site.clock)
    found = up.version(client, NAS)
    assert (found["went_back"], found["way"], found["wanted"]) == (True, "tonight", False)
    assert put(client, "/api/office/installation/update", {"on": True}).status_code == 200
    assert up.asks() == 0 and not up.version(client, NAS)["went_back"]
    update_wanted(up.layout, "1.2.0", up.site.clock)
    up.newer("1.2.1")
    assert not up.version(client, NAS)["went_back"]


# ── on Today (REL-024) ──────────────────────────────────────────────────────
@pytest.mark.spec("REL-024.a", "REL-024.b")
def test_the_notice_is_no_card(up: Up) -> None:
    client = up.client()
    quiet = up.today(client)
    assert quiet.update is not None and quiet.update.version == "1.2.0"
    assert quiet.cards == [] and quiet.weather == "clear"


@pytest.mark.spec("REL-024.c")
def test_not_now_per_user_until_the_next(up: Up) -> None:
    alex, sam = up.client(), up.client("sam")
    assert put(alex, "/api/today/update", {"show": False}).status_code == 200
    assert up.today(alex).update is None and up.today(sam).update is not None
    put(alex, "/api/today/update", {"show": True})
    assert up.today(alex).update is not None
    put(alex, "/api/today/update", {"show": False})
    up.newer("1.2.1")
    again = up.today(alex).update
    assert again is not None and again.version == "1.2.1"


@pytest.mark.spec("REL-024.d", "REL-022.b")
def test_nothing_newer(up: Up, monkeypatch: pytest.MonkeyPatch) -> None:
    client = up.client()
    up.asks()
    up.instance.release_check.want("alex", NAS)
    up.instance.release_check.set_enabled("alex", False)
    assert up.today(client).update is None and up.version(client, NAS) is None
    assert up.asks() == 1  # and the note is gone
    up.instance.release_check.set_enabled("alex", True)
    up.newer("1.1.0")
    assert up.today(client).update is None
