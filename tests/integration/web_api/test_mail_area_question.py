"""Which area is this mail for (mail/triage, #29): asked on Today and on the opened mail.

MTR-034.a/b, MTR-035.a/b.
Synthetic only: example.com senders, PDFs made at runtime.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.fixtures.followups import episodes
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

DESK = "Invoice December, flex desk"
SENDER = "Coworking De Werf <billing@example.com>"
PDF = "application/pdf"


@dataclass
class Site:
    t: Triaged
    client: TestClient

    def unsure(self, subject: str, category: str = "action", **kwargs: Any) -> int:
        """Deliver a mail that ``scope.assign`` guesses is for Example BV, but not surely."""
        t = self.t
        t.places[subject] = t.bv
        t.sure[subject] = 0.4
        t.decisions[subject] = (category, 0.9, "a bill to pay")
        t.deliver(subject, sender=SENDER, **kwargs)
        t.sweep()
        return t.mail(subject).item_id

    def cards(self) -> list[dict[str, Any]]:
        answer = self.client.get("/api/today")
        assert answer.status_code == 200, answer.text
        return answer.json()["cards"]

    def asked(self, item_id: int) -> dict[str, Any] | None:
        found = [c for c in self.cards() if c["id"] == f"mailarea:{item_id}"]
        return found[0] if found else None

    def press(self, card: str, what: str, body: dict[str, Any] | None = None) -> None:
        answer = self.client.post(
            f"/api/today/cards/{card}/{what}", json=body or {}, headers={"Origin": ORIGIN}
        )
        assert answer.status_code == 200, answer.text

    def scope(self, item_id: int) -> int:
        return self.t.instance.scopes.item(item_id).scope_id


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Site]:
    with triaged(tmp_path) as t:
        site = make_site(t.instance, t.rig.claimed.clock)
        client = log_in(site, app_client(site, fake_build(tmp_path / "built")))
        yield Site(t, client)


@pytest.mark.spec("MTR-034.a")
def test_asked_on_today(s: Site) -> None:
    s.t.add(tidy=False)
    s.t.gists[DESK] = "The bill for a flex desk in December."
    mail = s.unsure(DESK)
    assert s.scope(mail) == s.t.household
    card = s.asked(mail)
    assert card is not None
    assert (card["kind"], card["area"]) == ("question", s.t.household)
    assert card["asks"] == {"kind": "area", "one": "Coworking De Werf", "other": "", "amount": None}
    assert card["why"] == "The bill for a flex desk in December."
    assert [(a["id"], a["label"]) for a in card["answers"]] == [
        (str(s.t.bv), "Example BV"),
        (str(s.t.household), "Household"),
    ]


@pytest.mark.spec("MTR-034.b")
def test_not_asked(s: Site) -> None:
    t = s.t
    old = t.instance.clock() - timedelta(days=5)
    t.places["Old bill"], t.sure["Old bill"] = t.bv, 0.4
    t.decisions["Old bill"] = ("action", 0.9, "a bill to pay")
    t.deliver("Old bill", sender=SENDER, internal_date=old)
    c = t.add(tidy=False)
    t.places["Sure"] = t.bv
    t.decisions["Sure"] = ("action", 0.9, "a bill to pay")
    t.deliver("Sure", sender=SENDER)
    t.sweep()
    sure = t.mail("Sure").item_id
    news = s.unsure("Newsletter", "fyi")
    t.instance.mail.confirm_backfill("alex", c.id, "10")
    t.sweep()
    backfilled = t.mail("Old bill").item_id
    assert [s.asked(i) for i in (sure, news, backfilled)] == [None, None, None]
    mail = s.unsure(DESK)
    assert s.asked(mail) is not None
    t.instance.mail.move_area("alex", sure, t.household)
    t.instance.scopes.remove_scope("alex", t.bv)
    assert s.asked(mail) is None


@pytest.mark.spec("MTR-035.a")
def test_answered_with_another_area_and_undone(s: Site) -> None:
    t = s.t
    t.add(tidy=False)
    t.fields["desk.pdf"] = {"type": "invoice", "title": "Flex desk December"}
    mail = s.unsure(DESK, "document", attachments=(("desk.pdf", PDF, pdf("Flex desk")),))
    (paper,) = t.instance.archive.documents_from(mail)
    done = t.instance.assistant.request(
        "todo.create", t.household, {"title": "Pay the desk", "follows_up": mail}, "a test"
    )
    assert done.state == "applied"
    (todo,) = t.instance.todos.following(mail)
    card = f"mailarea:{mail}"
    s.press(card, "answer", {"answer": str(t.bv)})
    assert [s.scope(i) for i in (mail, paper.item_id, todo.item_id)] == [t.bv] * 3
    assert s.asked(mail) is None
    assert any("Example BV" in e.why for e in episodes(t.instance, t.bv))
    s.press(card, "undo")
    assert [s.scope(i) for i in (mail, paper.item_id, todo.item_id)] == [t.household] * 3
    assert s.asked(mail) is not None


@pytest.mark.spec("MTR-035.b")
def test_kept_dropped_and_shown_on_the_mail(s: Site) -> None:
    s.t.add(tidy=False)
    first = s.unsure(DESK)
    second = s.unsure("Invoice January, flex desk")
    opened = s.client.get(f"/api/mail/{first}")
    assert opened.status_code == 200, opened.text
    assert [c["id"] for c in opened.json()["questions"]] == [f"mailarea:{first}"]
    s.press(f"mailarea:{first}", "answer", {"answer": str(s.t.household)})
    s.press(f"mailarea:{second}", "not-for-me")
    assert [s.scope(i) for i in (first, second)] == [s.t.household] * 2
    assert [s.asked(i) for i in (first, second)] == [None, None]
    assert s.client.get(f"/api/mail/{first}").json()["questions"] == []
    s.t.sweep()
    assert [s.asked(i) for i in (first, second)] == [None, None]
