"""The web UI shell, plain language, help, feedback and empty states (platform/web-ui, friendly-ui).

Browser-only behaviour (focus, themes as rendered, the quick jump, accessibility) is in
``tests/e2e/test_ui_browser.py``. Pages and synthetic data come from ``tests/fixtures/ui_pages.py``.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path

import pytest
from bs4 import Tag
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.web import ui
from autodo.adapters.web.app import create_web_app
from autodo.core.health import CheckResult, HealthReport, Status
from autodo.health import HealthService
from autodo.instance import Instance
from tests.fixtures.html import attr, one, select, text, texts
from tests.fixtures.instance import PASSWORD, claim
from tests.fixtures.synthetic.assistant import EXAMPLE
from tests.fixtures.ui_pages import NOT_PAGES, TEMPLATES, Ids, existing, inventory, populate
from tests.integration.web.conftest import ORIGIN, Site, _site  # pyright: ignore[reportPrivateUsage]

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    """``alex`` and ``sam``, the example module, and the synthetic data of the page inventory."""
    claimed = claim(tmp_path / "state", llm_factory=FakeFactory(), modules=(EXAMPLE,))
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = _site(instance, claimed.clock, claimed.recovery_key)
    yield made
    instance.close()


@pytest.fixture(autouse=True)
def health(site: Site) -> None:
    site.health = HealthService(site.instance).run


@pytest.fixture
def ids(site: Site) -> Ids:
    site.logged_in()  # unlocks the vault
    return populate(site.instance)


def post(client: TestClient, path: str, **data: str) -> object:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


class Visible(HTMLParser):
    """The text a sighted user sees without expanding anything.

    Skips scripts, closed dialogs, screen-reader-only text, the body of closed ``<details>`` (its
    ``<summary>`` stays) and options a closed ``<select>`` doesn't show.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.parts: list[str] = []
        self.in_summary: list[bool] = []

    def hidden(self) -> bool:
        return any(h for _, h in self.stack)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        hide = (
            tag in {"script", "style", "head", "template", "dialog"}
            or "sr-only" in classes
            or (tag == "option" and "selected" not in a)
        )
        parent_closed_details = bool(self.stack) and self.stack[-1][0] == "details-closed"
        if tag == "summary" and parent_closed_details:
            self.stack.append(("summary", False))
            return
        if parent_closed_details:
            hide = True
        name = "details-closed" if tag == "details" and "open" not in a else tag
        if tag in VOID:
            return
        self.stack.append((name, hide))

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            name = self.stack[i][0]
            if name == tag or (tag == "details" and name == "details-closed"):
                del self.stack[i:]
                return

    def handle_data(self, data: str) -> None:
        if not self.hidden():
            self.parts.append(data)

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.parts))


def visible(html: str) -> str:
    parser = Visible()
    parser.feed(html)
    return parser.text()


def sidebar(html: str) -> Tag:
    return one(html, "nav[aria-label=Main]")


# ── the page inventory ──────────────────────────────────────────────────────
def test_the_inventory_covers_every_page(site: Site) -> None:
    """A page added to the app without being added to the inventory fails here."""
    app = create_web_app(site.context())
    paths = {
        r.path  # type: ignore[attr-defined]
        for r in app.routes
        if "GET" in (getattr(r, "methods", None) or set()) and not r.path.startswith("/static")  # type: ignore[attr-defined]
    }
    site.logged_in()
    listed = inventory(populate(site.instance))
    for path in sorted(paths - NOT_PAGES):
        if "{" in path:
            marker = TEMPLATES.get(path)
            assert marker, f"{path} is not in the page inventory"
            assert any(marker in p and p != marker for p in listed), path
        else:
            assert path in listed, f"{path} is not in the page inventory"


# ── UIX-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-001.a")
def test_the_shell_is_the_same_everywhere(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    for path in inventory(ids):
        response = client.get(path)
        assert response.status_code == 200, path
        page = response.text
        assert text(one(page, "a[href='#content']")) == "Skip to content", path
        assert one(page, "header h1"), path
        assert one(page, "header [data-testid=health-indicator]"), path
        assert one(page, "header details[data-testid=user-menu]"), path
        assert len(select(sidebar(page), "[aria-current=page]")) == 1, path
    for path in ("/login", "/recovery"):
        page = site.client().get(path).text
        assert one(page, "[data-testid=card-page]") and not select(page, "nav[aria-label=Main]")


# ── UIX-002 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-002.a")
def test_every_page_within_two_clicks(site: Site, ids: Ids) -> None:
    client = site.logged_in()

    def links(path: str) -> set[str]:
        page = client.get(path).text
        page = re.sub(r"<dialog.*?</dialog>", "", page, flags=re.S)
        return {h.split("#")[0] for h in re.findall(r'<a [^>]*href="(/[^"]*)"', page)}

    one = links("/")
    two = set(one)
    for path in one:
        if not path.startswith("/static"):
            two |= links(path)
    three = set(two)
    for path in two:
        if not path.startswith("/static"):
            three |= links(path)
    # the page of one record is one click from its list
    records = {
        f"/connections/{ids.connection}": "/connections",
        f"/mailboxes/{ids.mailbox}": "/mailboxes",
        f"/mail/{ids.mail}": "/mail",
        f"/todos/{ids.todo}": "/todos",
        f"/documents/{ids.document}": "/documents",
        f"/ledger/transactions/{ids.transaction}": f"/ledger/accounts/{ids.account}",
        f"/actions/{ids.action}": "/actions",
        f"/subjects/{ids.subject}": "/subjects",
        f"/conversations/{ids.conversation}": "/conversations",
        f"/items/{ids.letter}": f"/subjects/{ids.subject}",
    }
    for path in inventory(ids):
        if path in records:
            assert path in links(records[path]), f"{path} is not on {records[path]}"
            assert path in three, f"{path} is too many clicks from Home"
        else:
            assert path in two, f"{path} is too many clicks from Home"
    for path in existing(ids):  # every URL that existed before keeps answering
        assert client.get(path).status_code == 200, path


@pytest.mark.spec("UIX-002.b")
def test_settings_are_grouped(site: Site) -> None:
    client = site.logged_in()
    page = one(client.get("/settings").text, "[data-testid=settings-home]")
    assert texts(page, "h2") == ["You", "People", "Connections", "Safety", "This computer"]
    wanted = {
        "Your account": "/account",
        "Who can log in": "/users",
        "AI models": "/connections",
        "Mailboxes": "/mailboxes",
        "Cloud storage": "/settings/cloud",
        "Activity": "/audit",
        "Name and home network": "/settings/computer",
        "Security certificate": "/tls",
        "System status": "/health",
    }
    listed = {text(a): attr(a, "href") for a in select(page, "[data-settings-page] a")}
    assert listed == wanted
    for label, href in wanted.items():
        opened = client.get(href)
        assert opened.status_code == 200
        assert f"<title>{label} · autodo</title>" in opened.text, label


@pytest.mark.spec("UIX-002.c")
def test_scopes_in_the_sidebar(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    for path in ("/", "/settings", f"/scopes/{ids.garden}"):
        nav = sidebar(client.get(path).text)
        subs = [(attr(a, "href"), attr(a, "data-scope")) for a in select(nav, "a[data-scope]")]
        assert sorted(subs) == sorted(
            [(f"/scopes/{ids.household}", "Household"), (f"/scopes/{ids.example_bv}", "Example BV")]
        )
        headings = texts(nav, "h2")
        assert headings == ["Your things", "Areas"]
        order = [a.get("data-nav") or a.get("data-scope") for a in select(nav, "a")]
        assert order.index("scopes") < order.index("Household") < order.index("assistant")
        assert order.index("assistant") < order.index("settings")
        assert "Garden" not in order and "conversations" not in order
        assert "Conversations" not in texts(nav, "a")


# ── UIX-003 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-003.a")
def test_no_internal_names_at_first_sight(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    forbidden = [
        "local_only",
        "local_first",
        "cloud_only",
        "cloud_small",
        "cloud_large",
        "identifiers_and_entities",
        "without_local_redaction",
        site.instance.instance_id,
        "local_dir",
    ]
    forbidden += [w.name for w in site.instance.llm.registry.all()]
    for path in inventory(ids):
        shown = visible(client.get(path).text)
        for name in forbidden:
            assert name not in shown, f"{name} is visible on {path}"


@pytest.mark.spec("UIX-003.b")
def test_internal_values_stay_findable(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    page = client.get("/workloads").text
    section = one(page, "[data-workload='example.summarise']")
    details = one(section, "[data-testid=tech]")
    raw = text(details)
    assert "example.summarise" in raw and "local_first" in raw and "identifiers" in raw
    assert "Summarises a synthetic message" in raw
    shown = text(section)
    label = ui.workload_label("example.summarise")
    assert shown.index(label) < shown.index(raw)
    summary = select(section, "summary")[0]
    assert label in text(summary) and "This computer first" in text(summary)


@pytest.mark.spec("UIX-003.c")
def test_every_tool_and_task_has_a_plain_label(site: Site, ids: Ids) -> None:
    """Every shipped tool and AI task has a glossary entry; descriptions stay in Technical details.

    The ``example`` module and ``example.summarise`` are test fixtures, not shipped features.
    """
    tools = [t for t in site.instance.assistant.tools.all() if t.module != "example"]
    workloads = [w for w in site.instance.llm.registry.all() if w.name != "example.summarise"]
    for t in tools:
        label, line = ui.TOOL_GLOSSARY[t.name]
        assert label and line and label != t.description, t.name
    for w in workloads:
        label, line = ui.WORKLOAD_GLOSSARY[w.name]
        assert label and line and label != w.description, w.name
    client = site.logged_in()
    descriptions = [t.description for t in site.instance.assistant.tools.all()]
    descriptions += [w.description for w in site.instance.llm.registry.all()]
    for path in inventory(ids):
        shown = visible(client.get(path).text)
        for d in descriptions:
            assert d not in shown, f"{d!r} is visible on {path}"


# ── UIX-004 ─────────────────────────────────────────────────────────────────
class Fields(HTMLParser):
    """Form fields outside dialogs, and whether each has a visible label."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.labels_for: set[str] = set()
        self.open_labels = 0
        self.in_dialog = 0
        self.fields: list[tuple[str, str | None, bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "dialog":
            self.in_dialog += 1
        elif tag == "label":
            self.open_labels += 1
            if a.get("for"):
                self.labels_for.add(a["for"] or "")
        elif (
            tag in {"input", "select", "textarea"}
            and not self.in_dialog
            and a.get("type") not in {"hidden", "submit"}
        ):
            self.fields.append((a.get("name") or "", a.get("id"), self.open_labels > 0))

    def handle_endtag(self, tag: str) -> None:
        if tag == "dialog":
            self.in_dialog -= 1
        elif tag == "label":
            self.open_labels -= 1


@pytest.mark.spec("UIX-004.b")
def test_the_inventory_is_complete(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    pages = {h.page.split("#")[0] for h in ui.HELP.values() if h.page}
    pages |= {f"/scopes/{ids.household}"}
    for key, entry in ui.HELP.items():
        assert entry.label.strip() and entry.hint.strip() and entry.explain.strip(), key
    for path in sorted(pages):
        page = client.get(path).text
        parser = Fields()
        parser.feed(page)
        for name, field_id, wrapped in parser.fields:
            assert wrapped or (field_id and field_id in parser.labels_for), f"{name} on {path}"
    # every entry that names a page is on it, with its hint and its Explain more text
    for key, entry in ui.HELP.items():
        if not entry.page:
            continue
        page = html.unescape(client.get(entry.page.split("#")[0]).text)
        assert entry.hint in page and entry.explain in page, key


# ── UIX-005 ─────────────────────────────────────────────────────────────────
def defaults_section(client: TestClient) -> Tag:
    return one(client.get("/workloads").text, "[data-workload='*']")


def advanced(section: Tag) -> Tag:
    """The first Advanced section: the defaults' (the second holds the currency)."""
    return select(section, "[data-testid=advanced]")[0]


@pytest.mark.spec("UIX-005.a")
def test_advanced_is_collapsed_by_default(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    page = client.get("/workloads").text
    defaults = one(page, "[data-workload='*']")
    box, currency = select(defaults, "[data-testid=advanced]")
    for section in (box, currency):
        assert not section.has_attr("open")
        assert "changed" not in text(one(section, ":scope > summary"))
    for name in ("thinking", "threshold", "cloud_start", "judge_rate"):
        assert select(box, f"[name={name}]"), name
    assert select(currency, "[name=currency]")
    for task in select(page, "[data-workload]:not([data-workload='*'])"):
        assert all(d.find_parent("details") for d in select(task, "input, select")), task
        assert not any(d.has_attr("open") for d in select(task, "details"))
    choice = select(defaults, "[name=without_local_redaction]")
    assert choice and not any(c.find_parent("details") for c in choice)


@pytest.mark.spec("UIX-005.b")
def test_changed_advanced_settings_are_announced(site: Site, ids: Ids) -> None:
    site.instance.llm.set_policy("alex", "*", "local_first", "", "0.9", "send", "", "0.05", "on")
    client = site.logged_in()
    assert "1 changed" in text(one(advanced(defaults_section(client)), ":scope > summary"))


@pytest.mark.spec("UIX-005.c")
def test_errors_open_the_section(site: Site, ids: Ids) -> None:
    client = site.logged_in()
    response = client.post(
        "/workloads/defaults",
        data={
            "mode": "local_first",
            "threshold": "2",
            "without_local_redaction": "wait",
            "budget": "",
            "judge_rate": "0",
            "profile": "on",
        },
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 400
    box = advanced(one(response.text, "[data-workload='*']"))
    assert box.has_attr("open")
    field = one(box, "[id='threshold-defaults']")
    assert attr(field, "aria-invalid") == "true" and attr(field, "value") == "2"
    assert "from 0 to 1" in text(one(box, "[id='threshold-defaults-error']"))


# ── UIX-006 (as served; the browser side is in the e2e tests) ───────────────
@pytest.mark.spec("UIX-006.a")
def test_the_theme_is_served_with_the_page(site: Site) -> None:
    alex = site.logged_in("alex")
    response = post(alex, "/account/theme", theme="dark", back_to="/settings")
    assert response.status_code == 303  # type: ignore[attr-defined]
    second = site.logged_in("alex")  # another browser
    for path in ("/", "/settings", "/account"):
        assert '<html lang="en" data-theme="autodo-dark">' in second.get(path).text
    sam = site.logged_in("sam")
    assert '<html lang="en">' in sam.get("/").text
    post(sam, "/account/theme", theme="light")
    assert '<html lang="en" data-theme="autodo-light">' in sam.get("/").text
    assert '<html lang="en" data-theme="autodo-dark">' in second.get("/").text
    assert site.client().get("/login").text.count("data-theme") == 0


# ── UIX-007 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-007.a")
def test_saving_is_confirmed(site: Site) -> None:
    client = site.logged_in()
    response = client.post(
        "/settings/instance",
        data={"name": "alex-laptop", "lan": "", "hostnames": ""},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 303
    page = client.get(response.headers["location"]).text
    status = one(page, "[role=status]")
    assert "This computer is called alex-laptop" in text(status)
    assert select(status, "[data-dismiss]")


@pytest.mark.spec("UIX-007.b")
def test_refusals_explain_what_to_do(site: Site) -> None:
    client = site.logged_in()
    response = client.post(
        "/users",
        data={"username": "Alex Smith", "password": PASSWORD, "password2": PASSWORD + "x"},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 400
    page = response.text
    name = one(page, "#new-username")
    assert attr(name, "value") == "Alex Smith" and attr(name, "aria-invalid") == "true"
    assert "lowercase letters, digits or hyphens" in text(one(page, "#new-username-error"))
    assert "do not match" in text(one(page, "#new-password-error"))
    for field in ("new-password", "new-password2"):
        assert not one(page, f"#{field}").has_attr("value")
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]


@pytest.mark.spec("UIX-007.c")
def test_removing_asks_first_without_scripts(site: Site) -> None:
    client = site.logged_in()
    page = client.get("/users").text
    form = one(page, "form[action='/users/sam/remove']")
    assert attr(form, "data-confirm-title") == "Remove sam?"
    assert "no longer log in" in str(form) and attr(form, "data-confirm-ok") == "Remove sam"
    asked = client.post("/users/sam/remove", headers={"Origin": ORIGIN})
    assert asked.status_code == 200
    assert "<title>Remove sam? · autodo</title>" in asked.text
    assert "sam will no longer be able to log in" in asked.text
    assert "Cancel" in texts(asked.text, "main a[href='/users']")
    assert [u.name for u in site.instance.users()] == ["alex", "sam"]
    done = client.post("/users/sam/remove", data={"confirm": "yes"}, headers={"Origin": ORIGIN})
    assert done.status_code == 200
    assert [u.name for u in site.instance.users()] == ["alex"]


# ── UIX-008 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-008.a")
def test_no_ai_model_yet(site: Site) -> None:
    page = site.logged_in().get("/connections").text
    empty = one(page, "[data-testid=empty-state]")
    assert "needs an AI model before it can do anything" in text(empty)
    assert text(one(page, "a[href='#add']")) == "Add your first AI model"


@pytest.mark.spec("UIX-008.b")
def test_no_scopes_yet(site: Site) -> None:
    page = site.logged_in().get("/scopes").text
    empty = one(page, "[data-testid=empty-state]")
    assert "for example your household or your business" in text(empty)
    assert "for example your household or your business" in text(empty)
    assert "Create your first area" in texts(page, "a")


# ── UIX-009 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-009.a")
def test_a_local_model_through_a_preset(site: Site) -> None:
    client = site.logged_in()
    page = client.get("/connections").text
    add = one(page, "#add")
    address = advanced(add)
    assert not address.has_attr("open")
    assert one(add, "#connection-url") is one(address, "#connection-url")
    response = client.post(
        "/connections",
        data={"preset": "ollama", "name": "laptop-ollama", "model": "llama3.2", "base_url": ""},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 200, response.text
    (c,) = site.instance.llm.connections()
    assert (c.base_url, c.kind, c.model_class.value) == (
        "http://host.containers.internal:11434/v1",
        "openai_compatible",
        "local",
    )


# ── UIX-010 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("UIX-010.b")
def test_status_is_not_colour_alone(site: Site) -> None:
    def failing() -> HealthReport:
        return HealthReport((CheckResult("cloud-storage", Status.FAIL, "synthetic"),), site.clock())

    site.health = failing
    page = site.logged_in().get("/").text
    indicator = one(page, "[data-testid=health-indicator]")
    assert one(indicator, "[href='/static/icons.svg#circle-alert']")
    assert "Problem" in visible(str(indicator))


# ── CFG-005 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-005.a")
def test_settings_show_their_state(site: Site, ids: Ids) -> None:
    with site.instance.store.session() as session:
        session.record_mail_sweep(ids.mailbox, site.instance.clock(), "reachable", None)
    page = one(site.logged_in().get("/settings").text, "[data-testid=settings-home]")

    def state(key: str) -> str:
        return text(one(page, f"[data-settings-page={key}] [data-state]"))

    assert state("users") == "alex, sam"
    assert "laptop-ollama not tested yet" in state("connections")
    assert "home-mail reachable" in state("mailboxes")
    assert state("cloud") == "No cloud storage connected"
    assert "only this computer can open autodo" in state("computer")
    assert attr(one(page, "[data-testid=to-assistant]"), "href") == "/assistant"
