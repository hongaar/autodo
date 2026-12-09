"""How it sorts, on the web pages (assistant/tuning, mail/triage, assistant/memory).

TUN-001.a, TUN-002.a, TUN-006.a (page), TUN-008.b, TUN-010.a, TUN-011.a, TUN-014.a, MTR-015.a.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.fixtures.scopes import events, summaries
from tests.fixtures.triage import triaged
from tests.fixtures.tuning import (
    ENTRIES,
    EXTRACT,
    JUNK,
    MANY,
    MANY_SENTENCE,
    SORT,
    URGENT,
    Extracting,
    Sorting,
    sorting,
)
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


@dataclass
class TuningSite:
    s: Sorting
    client: TestClient


@pytest.fixture
def ts(tmp_path: Path) -> Iterator[TuningSite]:
    with sorting(tmp_path) as s:
        site = _site(s.instance, s.rig.claimed.clock)
        yield TuningSite(s, site.logged_in())


def section(page: str, workload: str) -> str:
    found = re.search(
        rf'<section[^>]*data-workload="{re.escape(workload)}".*?</section>', page, re.S
    )
    assert found, f"no section for {workload}"
    return found[0]


def slider(block: str, value: str) -> dict[str, str]:
    found = re.search(rf'<fieldset[^>]* data-slider="{value}"[^>]*>', block)
    assert found, f"no slider for {value}"
    return dict(re.findall(r'data-([a-z]+)="([^"]*)"', found[0]))


@pytest.mark.spec("TUN-001.a")
def test_only_opted_in_workloads_are_tunable(ts: TuningSite) -> None:
    page = ts.client.get(f"/areas/{ts.s.household}/tuning").text
    block = section(page, SORT)
    assert slider(block, URGENT) == {"slider": URGENT, "stop": "balanced", "origin": "default"}
    assert slider(block, JUNK) == {"slider": JUNK, "stop": "balanced", "origin": "default"}
    assert 'data-slider="normal"' not in block
    assert 'data-workload="scope.assign"' not in page


@pytest.mark.spec("TUN-002.a")
def test_a_child_area_inherits_overrides_and_clears(ts: TuningSite) -> None:
    s = ts.s
    s.instance.tuning.set_stop("alex", s.household, SORT, URGENT, "strict")
    url = f"/areas/{s.garden}/tuning"
    assert slider(section(ts.client.get(url).text, SORT), URGENT)["origin"] == "Household"
    assert slider(section(ts.client.get(url).text, SORT), URGENT)["stop"] == "strict"
    post(
        ts.client,
        f"/areas/{s.garden}/tuning/{SORT}/stops",
        **{"stop.urgent": "eager", "do": "save"},
    )
    shown = slider(section(ts.client.get(url).text, SORT), URGENT)
    assert (shown["stop"], shown["origin"]) == ("eager", "here")
    post(ts.client, f"/areas/{s.garden}/tuning/{SORT}/clear", value=URGENT)
    shown = slider(section(ts.client.get(url).text, SORT), URGENT)
    assert (shown["stop"], shown["origin"]) == ("strict", "Household")
    changes = [
        e.summary for e in reversed(events(s.rig)) if "of example.sort in Garden" in e.summary
    ]
    assert changes == [
        "alex set urgent of example.sort in Garden from Strict to Eager",
        "alex set urgent of example.sort in Garden from Eager to Strict (inherited)",
    ]


@pytest.mark.spec("TUN-006.a")
def test_forgetting_from_the_page(ts: TuningSite) -> None:
    s = ts.s
    thing = s.sort_new("Sale ends tonight")
    s.instance.tuning.change("alex", SORT, thing.item_id, JUNK)
    page = ts.client.get(f"/areas/{s.household}/memory").text
    [example_id] = re.findall(r'data-example="(\d+)"', page)
    assert "Sale ends tonight" in page
    post(ts.client, f"/areas/{s.household}/tuning/examples/{example_id}/forget")
    assert (
        "Sale ends tonight"
        not in section(ts.client.get(f"/areas/{s.household}/tuning").text, SORT).split(
            'data-testid="examples"'
        )[1]
    )


@pytest.mark.spec("TUN-008.b")
def test_the_page_says_what_it_will_send(ts: TuningSite) -> None:
    s = ts.s
    s.rig.model("cloud-a", s.answer)
    s.rig.add("cloud-a", "cloud_small")
    for index in range(50):
        s.sort_new(f"Item {index}")
    before = len(s.requests)
    url = f"/areas/{s.household}/tuning/{SORT}/stops"
    page = post(ts.client, url, **{"stop.urgent": "strict", "do": "preview", "size": "50"}).text
    assert 'data-calls="50"' in page
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    assert "This makes 50 calls, one per item." in text
    assert "They may go to a cloud model." in text
    assert len(s.requests) == before, "nothing runs before the user confirms"
    assert s.instance.tuning.stops(s.household, SORT)[URGENT].value == "balanced"


@pytest.mark.spec("TUN-010.a")
def test_a_guidance_line_for_one_workload(ts: TuningSite) -> None:
    s = ts.s
    post(ts.client, f"/areas/{s.household}/tuning/{SORT}/lines", text="Parcel updates are junk")
    memory = ts.client.get(f"/areas/{s.household}/memory").text
    rule = re.search(r'<li[^>]* data-kind="rule".*?</li>', memory, re.S)
    assert rule and "Parcel updates are junk" in rule[0]
    assert f'data-workload="{SORT}"' in rule[0] and 'data-source="user"' in rule[0]
    s.sort_new("Parcel on its way")
    assert "Parcel updates are junk" in s.requests[-1]["scope_context"]
    s.instance.scopes.assign("job:test", "test-item", "Placed", "A synthetic text.", s.household)
    assert "Parcel updates are junk" not in str(s.other_requests[-1])


@pytest.mark.spec("TUN-011.a")
def test_the_page_and_its_links(ts: TuningSite) -> None:
    s = ts.s
    overview = ts.client.get(f"/areas/{s.household}").text
    link = re.search(
        r'<a href="(/areas/\d+/tuning)"[^>]*>(?:<svg[^>]*>.*?</svg>)?How it sorts</a>',
        overview,
        re.S,
    )
    assert link, "the area page links to How it sorts"
    page = ts.client.get(link[1])
    assert page.status_code == 200
    block = section(page.text, SORT)
    assert 'data-testid="defaults-summary">Uses the default settings.</p>' in block
    controls = re.search(r'<details[^>]* data-testid="tuning-controls"[^>]*>', block)
    assert controls and " open" not in controls[0]


@pytest.mark.spec("MTR-015.a")
def test_mail_triage_is_tunable(tmp_path: Path) -> None:
    with triaged(tmp_path) as t:
        client = _site(t.instance, t.rig.claimed.clock).logged_in()
        t.instance.assistant  # noqa: B018 - declares the modules
        t.instance.scopes.set_modules("alex", t.household, False, ["mail"])
        t.add(tidy=False)
        t.deliver("Hello")
        t.sweep()
        item_id = t.mail("Hello").item_id
        page = client.get(f"/mail/{item_id}").text
        link = re.search(r'<a href="([^"]+)" data-testid="tuning-link">', page)
        assert link and link[1] == f"/areas/{t.household}/tuning#mail.triage"
        assert "How mail is sorted" in page
        listing = client.get("/mail").text
        assert f'href="/areas/{t.household}/tuning#mail.triage"' in listing
        block = section(client.get(link[1].split("#")[0]).text, "mail.triage")
        assert slider(block, "action") == {
            "slider": "action",
            "stop": "balanced",
            "origin": "default",
        }
        assert slider(block, "noise") == {"slider": "noise", "stop": "strict", "origin": "default"}
        assert "How sure before Action" in block and "How sure before Noise" in block


def choice(block: str, key: str) -> dict[str, str]:
    found = re.search(rf'<fieldset[^>]* data-choice="{key}"[^>]*>', block)
    assert found, f"no choice {key}"
    return dict(re.findall(r'data-([a-z]+)="([^"]*)"', found[0]))


@pytest.mark.spec("TUN-014.a")
def test_a_choice_is_inherited_and_reaches_its_workload(ts: TuningSite) -> None:
    s = ts.s
    post(
        ts.client,
        f"/areas/{s.household}/tuning/{EXTRACT}/stops",
        **{"choice.entries": MANY, "do": "save"},
    )
    block = section(ts.client.get(f"/areas/{s.garden}/tuning").text, EXTRACT)
    assert choice(block, ENTRIES) == {"choice": ENTRIES, "option": MANY, "origin": "Household"}
    assert "Many" in block and "Few" in block
    x = Extracting(s)
    sent = x.handle(x.add("A list", [], scope=s.garden))
    assert MANY_SENTENCE in sent["guidance"]
    assert MANY_SENTENCE in s.extract_requests[-1]["guidance"]
    s.sort_new("Sorted too", scope=s.garden)
    assert MANY_SENTENCE not in html.unescape(str(s.requests[-1]))
    assert "alex set Entries of example.extract in Household from Few to Many" in summaries(s.rig)
