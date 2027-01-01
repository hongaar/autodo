"""The autodo.now website build (capability site/website, WWW)."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.fixtures.html import attr, maybe, one, parse, select, text, texts
from tests.fixtures.synthetic.site import CHANGELOG, record, write_launcher, write_records
from tools.site import SIGNER, BuildError, Inputs, main, render
from tools.site.docs import APP_SOURCES, app_links

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "site"
APP = tuple(ROOT / p for p in APP_SOURCES)


def _inputs(
    tmp: Path,
    *records: dict[str, object],
    launcher: bool = True,
    changelog: str = CHANGELOG,
    sources: Path = SOURCES,
) -> Inputs:
    (tmp / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    return Inputs(
        sources=sources,
        changelog=tmp / "CHANGELOG.md",
        releases=write_records(tmp / "records", *records),
        launcher=write_launcher(tmp / "launcher") if launcher else tmp / "no-launcher",
    )


def _standard(tmp: Path, **kw: object) -> Inputs:
    return _inputs(tmp, record("1.0.0", "stable"), record("1.1.0-rc.1", "next"), **kw)  # type: ignore[arg-type]


def _page(files: dict[str, bytes], name: str) -> str:
    return files[name].decode()


# ── WWW-001 build ─────────────────────────────────────────────────────────────
@pytest.mark.spec("WWW-001.a")
def test_every_page_and_file_is_written(tmp_path: Path) -> None:
    inputs = _standard(tmp_path)
    out = tmp_path / "out"
    args = [
        "build",
        "--out",
        str(out),
        "--sources",
        str(SOURCES),
        "--changelog",
        str(inputs.changelog),
    ]
    args += ["--releases", str(inputs.releases), "--launcher", str(inputs.launcher)]
    assert main(args) == 0
    for name in (
        "index.html",
        "changelog/index.html",
        "404.html",
        "site.css",
        "fonts/fraunces.woff2",
        "fonts/dm-mono-400.woff2",
        "fonts/dm-mono-500.woff2",
        "favicon.svg",
        "docs/index.html",
        "docs/calendar-feed/index.html",
    ):
        assert (out / name).is_file(), name
    for name in ("releases.json", "SHA256SUMS", ".nojekyll"):
        assert (out / name).is_file(), name
    assert not (out / "install").exists()
    assert (out / "CNAME").read_text() == "autodo.now\n"
    assert (out / ".nojekyll").read_bytes() == b""


@pytest.mark.spec("WWW-001.b")
def test_same_inputs_same_bytes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = _standard(tmp_path)
    first = render(inputs)
    monkeypatch.setattr("time.time", lambda: 2_000_000_000.0)  # a later "now" changes nothing
    second = render(inputs)
    assert first == second
    a, b = tmp_path / "a", tmp_path / "b"
    assert (
        main(
            [
                "build",
                "--out",
                str(a),
                "--releases",
                str(inputs.releases),
                "--changelog",
                str(inputs.changelog),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "build",
                "--out",
                str(b),
                "--releases",
                str(inputs.releases),
                "--changelog",
                str(inputs.changelog),
            ]
        )
        == 0
    )
    files_a = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
    assert files_a == sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file())
    assert all((a / f).read_bytes() == (b / f).read_bytes() for f in files_a)


# ── WWW-010 the story page ────────────────────────────────────────────────────
def _features_sources(tmp: Path, features: str, highlights: str = "") -> Path:
    sources = tmp / "site"
    shutil.copytree(SOURCES, sources)
    (sources / "features.toml").write_text(features + highlights, encoding="utf-8")
    return sources


def _planned(home: str) -> list[str]:
    box = maybe(home, "[data-features=planned]")
    return [] if box is None else [attr(f, "data-feature") for f in select(box, "[data-feature]")]


@pytest.mark.spec("WWW-010.a")
def test_chapters_with_screens(tmp_path: Path) -> None:
    home = _page(render(_standard(tmp_path)), "index.html")
    contents = {attr(a, "href") for a in select(one(home, "[data-contents]"), "a")}
    for chapter in ("today", "mail", "papers", "calendar", "money", "ask", "connectors", "install"):
        section = one(home, f"[data-chapter={chapter}]")
        heading = one(section, "h2")
        assert text(heading) and f"#{attr(heading, 'id')}" in contents, chapter
        assert text(one(section, "[data-mock]")), chapter
    nevers = select(home, "[data-never]")
    assert len(nevers) == 4 and all(text(n).startswith("Never") for n in nevers)
    links = {attr(a, "href") for a in select(home, "a")}
    assert "https://github.com/hongaar/autodo" in links
    assert "https://github.com/hongaar/autodo/blob/main/CONTRIBUTING.md" in links
    assert not parse(home).find_all("script")


@pytest.mark.spec("WWW-010.b")
def test_the_connectors_built_today(tmp_path: Path) -> None:
    words = text(one(_page(render(_standard(tmp_path)), "index.html"), "[data-chapter=connectors]"))
    for name in (
        "Proton Bridge",
        "Gmail",
        "IMAP",
        "Ollama",
        "LM Studio",
        "OpenRouter",
        "Anthropic",
        "OpenAI",
        "Google Drive",
        "Proton Drive",
        "CAMT.053",
        "MT940",
        "Proton Calendar",
        "Google Calendar",
    ):
        assert name in words, name


@pytest.mark.spec("WWW-010.c")
def test_planned_features_follow_the_releases(tmp_path: Path) -> None:
    sources = _features_sources(
        tmp_path,
        '[[feature]]\ntitle = "Alpha"\ntext = "In one-oh."\nsince = "1.0.0"\n'
        '[[feature]]\ntitle = "Early"\ntext = "In a preview."\nsince = "1.0.0-rc.2"\n'
        '[[feature]]\ntitle = "Beta"\ntext = "In one-one."\nsince = "1.1.0"\n'
        '[[feature]]\ntitle = "Gamma"\ntext = "Someday."\nsince = "planned"\n',
    )
    home = _page(
        render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources)), "index.html"
    )
    assert _planned(home) == ["Beta", "Gamma"]


@pytest.mark.spec("WWW-010.d")
def test_the_install_commands(tmp_path: Path) -> None:
    home = _page(render(_standard(tmp_path)), "index.html")
    chapter = one(home, "[data-chapter=install]")
    assert maybe(chapter, "#install") is not None
    install = one(chapter, "[data-install]")
    assert text(one(install, "[data-os=linux] [data-command]")) == (
        "curl -fsSL https://autodo.now/install.sh | sh"
    )
    assert text(one(install, "[data-os=windows] [data-command]")) == (
        "irm https://autodo.now/install.ps1 | iex"
    )
    radios = select(install, "input[type=radio]")
    assert len(radios) == 3 and len({attr(r, "name") for r in radios}) == 1
    labels = [text(one(install, f"label[for={attr(radio, 'id')}]")) for radio in radios]
    assert labels == ["Linux", "Windows", "NAS"]
    for system in ("linux", "windows"):
        assert attr(one(install, f"[data-os={system}] a"), "href") == "/docs/getting-started/"
    assert maybe(chapter, "[data-prerelease]") is None


@pytest.mark.spec("WWW-010.e")
def test_before_the_first_stable_release(tmp_path: Path) -> None:
    files = render(_inputs(tmp_path, record("1.0.0-rc.3", "next")))
    chapter = one(_page(files, "index.html"), "[data-chapter=install]")
    note = text(one(chapter, "[data-prerelease]"))
    assert "no stable release yet" in note and "1.0.0-rc.3" in note
    assert text(one(chapter, "[data-os=linux] [data-command]")) == (
        "curl -fsSL https://autodo.now/install.sh | sh -s -- --channel next"
    )
    assert text(one(chapter, "[data-os=windows] [data-command]")).endswith(
        "install.ps1))) --channel next"
    )


@pytest.mark.spec("WWW-010.e")
def test_no_release_at_all(tmp_path: Path) -> None:
    home = _page(render(_inputs(tmp_path)), "index.html")
    assert maybe(home, "[data-install]") is None
    assert "install.sh | sh" not in text(home) and "| iex" not in text(home)
    note = one(one(home, "[data-chapter=install]"), "[data-prerelease]")
    assert "https://github.com/hongaar/autodo#container" in {
        attr(a, "href") for a in select(note, "a")
    }


NEWEST_FIXED_FIRST = """\
# Changelog

## 1.1.0-rc.2 (2026-12-18)
### Fixed
- Mail from a long thread no longer shows twice.
### New
- You can now pin a todo to the top of Home.
- Papers can now be printed.

## 1.0.0 (2026-12-10)
### New
- autodo sorts your mailbox and turns bills into todos.
"""


@pytest.mark.spec("WWW-010.f")
@pytest.mark.parametrize(
    "picked", [None, "Pinned todos stay on top."], ids=["first-new", "hand-picked"]
)
def test_the_newest_release_and_its_highlight(tmp_path: Path, picked: str | None) -> None:
    sources = tmp_path / "site"
    shutil.copytree(SOURCES, sources)
    features = (SOURCES / "features.toml").read_text(encoding="utf-8").split("[highlights]")[0]
    if picked:
        features += f'[highlights]\n"1.1.0-rc.2" = "{picked}"\n'
    (sources / "features.toml").write_text(features, encoding="utf-8")
    inputs = _inputs(
        tmp_path,
        record("1.0.0", "stable"),
        record("1.1.0-rc.2", "next"),
        changelog=NEWEST_FIXED_FIRST,
        sources=sources,
    )
    latest = one(_page(render(inputs), "index.html"), "[data-chapter=install] [data-latest]")
    assert attr(latest, "data-latest") == "1.1.0-rc.2"
    words = text(latest)
    assert "Preview" in words
    assert text(one(latest, "[data-highlight]")) == (
        picked or "You can now pin a todo to the top of Home."
    )
    assert "Mail from a long thread" not in words and "Papers can now be printed" not in words
    assert "/changelog/#v1.1.0-rc.2" in {attr(a, "href") for a in select(latest, "a")}


# ── WWW-011 commands and verification ─────────────────────────────────────────
def _launcher_commands() -> list[str]:
    source = (ROOT / "launcher" / "autodo").read_text(encoding="utf-8")
    dispatch = source[source.index("case $command in") :]
    found = re.findall(r"^  ([a-z-]+)(?: \|[^)]*)?\) ", dispatch, re.M)
    return [c for c in found if c != "update-link"]  # the Update button's own (LCH-026)


@pytest.mark.spec("WWW-011.a")
def test_every_command_and_how_to_verify(tmp_path: Path) -> None:
    files = render(_standard(tmp_path))
    home = _page(files, "index.html")
    commands = text(one(home, "[data-commands] table"))
    launcher = _launcher_commands()
    assert {"install", "upgrade", "rollback", "uninstall", "help"} <= set(launcher)
    for command in launcher:
        assert f"autodo {command}" in commands, command
    verify = text(one(home, "[data-verify]"))
    assert "sha256sum -c" in verify and "https://autodo.now/SHA256SUMS" in verify
    digest = json.loads(files["releases.json"])["channels"]["stable"]["digest"]
    assert f"cosign verify ghcr.io/hongaar/autodo@{digest}" in verify
    assert f"--certificate-identity {SIGNER}" in verify
    assert (
        SIGNER == "https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main"
    )
    assert "--certificate-oidc-issuer https://token.actions.githubusercontent.com" in verify


@pytest.mark.spec("WWW-011.b")
def test_no_launcher_yet(tmp_path: Path) -> None:
    files = render(_standard(tmp_path, launcher=False))
    for name in (n for n in files if n.endswith(".html")):
        assert "| sh" not in text(_page(files, name)), name
    manual = text(one(_page(files, "index.html"), "[data-manual-note]"))
    assert "docker run" in manual and "podman" in manual and "ghcr.io/hongaar/autodo" in manual


@pytest.mark.spec("WWW-011.c")
def test_windows_with_wslc(tmp_path: Path) -> None:
    home = _page(render(_standard(tmp_path)), "index.html")
    windows = one(home, "#windows")
    words = text(windows)
    assert "WSL 3.0.5 or later" in words and "no Docker Desktop" in words
    assert "irm https://autodo.now/install.ps1 | iex" in words
    verify = text(one(home, "[data-verify]"))
    assert "Get-FileHash" in verify and "autodo.ps1" in verify
    assert "https://autodo.now/SHA256SUMS" in verify


# ── WWW-004 changelog ─────────────────────────────────────────────────────────
@pytest.mark.spec("WWW-004.a")
def test_one_anchored_section_per_version(tmp_path: Path) -> None:
    page = _page(render(_standard(tmp_path)), "changelog/index.html")
    sections = select(page, "[data-version]")
    assert [s["id"] for s in sections] == ["v1.1.0-rc.2", "v1.1.0-rc.1", "v1.0.0"]
    dates = [text(one(s, "[data-date]")) for s in sections]
    assert dates == ["2026-12-18", "2026-12-14", "2026-12-10"]
    assert [maybe(s, "[data-preview]") is not None for s in sections] == [True, True, False]
    assert "Heads-up" in texts(sections[2], "h3")


@pytest.mark.spec("WWW-004.b")
def test_unreleased_fragments_stay_off_the_site(tmp_path: Path) -> None:
    fragments = tmp_path / "changelog.d"
    fragments.mkdir()
    unreleased = "You can now teleport invoices"
    (fragments / "teleport.md").write_text(f"---\ntype: new\n---\n{unreleased}.\n")
    files = render(_standard(tmp_path))
    assert not any(unreleased.encode() in data for data in files.values())


@pytest.mark.spec("WWW-004.c")
def test_html_in_the_changelog_is_escaped(tmp_path: Path) -> None:
    evil = (
        "## 1.0.0 (2026-12-10)\n### Fixed\n"
        '- Shown as text: <script>alert(1)</script> <img src="https://example.com/x.png">\n'
        "- ![pic](https://example.com/y.png)\n"
    )
    page = _page(
        render(_inputs(tmp_path, record("1.0.0", "stable"), changelog=evil)), "changelog/index.html"
    )
    section = one(page, "[id='v1.0.0']")
    assert not parse(section).find_all(["script", "img"])
    assert "<script>alert(1)</script>" in text(section)
    assert "example.com/x.png" in text(section)


# ── WWW-005 releases.json ─────────────────────────────────────────────────────
@pytest.mark.spec("WWW-005.a")
def test_newest_release_per_channel(tmp_path: Path) -> None:
    records = [
        record("1.0.0", "stable"),
        record("1.0.1", "stable"),
        record("1.0.0-rc.2", "next"),
        record("1.1.0-rc.1", "next"),
    ]
    channels = json.loads(render(_inputs(tmp_path, *records))["releases.json"])["channels"]
    for channel, version in (("stable", "1.0.1"), ("next", "1.1.0-rc.1")):
        expected = next(r for r in records if r["version"] == version)
        got = channels[channel]
        assert got["version"] == version
        assert got["image"] == expected["image"] and got["digest"] == expected["digest"]
        assert got["launcher_sha256"] == expected["launcher_sha256"]
        assert got["changelog"] == f"https://autodo.now/changelog/#v{version}"


@pytest.mark.spec("WWW-005.b")
def test_next_falls_back_to_stable(tmp_path: Path) -> None:
    channels = json.loads(
        render(_inputs(tmp_path, record("1.1.0", "stable"), record("1.1.0-rc.3", "next")))[
            "releases.json"
        ]
    )["channels"]
    assert channels["next"] == channels["stable"]
    assert channels["next"]["version"] == "1.1.0"


@pytest.mark.spec("WWW-005.c")
@pytest.mark.parametrize(
    ("bad", "problem"),
    [
        (record("1.0.0", "stable", digest="sha256:abc"), "digest"),
        (
            {k: v for k, v in record("1.0.0", "stable").items() if k != "image"},
            "missing field(s) image",
        ),
        (record("1.0.0", "stable", launcher_sha256="nope"), "launcher_sha256"),
        (record("1.0.0-rc.1", "stable"), "can't be on the stable channel"),
    ],
    ids=["digest", "missing", "launcher", "rc-on-stable"],
)
def test_bad_records_fail_the_build(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bad: dict[str, object], problem: str
) -> None:
    inputs = _inputs(tmp_path, bad)
    with pytest.raises(BuildError, match=r"release\.json"):
        render(inputs)
    out = tmp_path / "out"
    assert (
        main(
            [
                "build",
                "--out",
                str(out),
                "--releases",
                str(inputs.releases),
                "--changelog",
                str(inputs.changelog),
            ]
        )
        == 1
    )
    err = capsys.readouterr().err
    assert "v1.0.0" in err and "release.json" in err and problem in err
    assert not out.exists()


def test_null_launcher_checksum_is_allowed(tmp_path: Path) -> None:
    files = render(_inputs(tmp_path, record("1.0.0", "stable", launcher_sha256=None)))
    assert json.loads(files["releases.json"])["channels"]["stable"]["launcher_sha256"] is None


# ── WWW-006 downloads ─────────────────────────────────────────────────────────
@pytest.mark.spec("WWW-006.a")
def test_checksums_match_the_served_files(tmp_path: Path) -> None:
    inputs = _standard(tmp_path)
    out = tmp_path / "out"
    assert (
        main(
            [
                "build",
                "--out",
                str(out),
                "--releases",
                str(inputs.releases),
                "--changelog",
                str(inputs.changelog),
                "--launcher",
                str(inputs.launcher),
            ]
        )
        == 0
    )
    listed = [line.split("  ", 1)[1] for line in (out / "SHA256SUMS").read_text().splitlines()]
    assert sorted(listed) == ["autodo", "autodo.ps1", "install.ps1", "install.sh", "releases.json"]
    result = subprocess.run(
        ["sha256sum", "-c", "SHA256SUMS"], cwd=out, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count(": OK") == 5
    for name in ("install.sh", "autodo", "install.ps1", "autodo.ps1"):
        assert (out / name).read_bytes() == (inputs.launcher / name).read_bytes()


@pytest.mark.spec("WWW-006.b")
def test_no_launcher_no_download(tmp_path: Path) -> None:
    files = render(_standard(tmp_path, launcher=False))
    for name in ("install.sh", "autodo", "install.ps1", "autodo.ps1"):
        assert name not in files
    sums = files["SHA256SUMS"].decode()
    assert sums == f"{hashlib.sha256(files['releases.json']).hexdigest()}  releases.json\n"


# ── WWW-007 no third-party anything ───────────────────────────────────────────
@pytest.mark.spec("WWW-007.a")
def test_the_built_site_is_clean(tmp_path: Path) -> None:
    from tools.site.check import CSP

    files = render(_standard(tmp_path))
    pages = [n for n in files if n.endswith(".html")]
    assert len(pages) == 4 + len(list((SOURCES / "docs").glob("*.md")))
    for name in pages:
        html = _page(files, name)
        soup = parse(html)
        policies = soup.find_all("meta", attrs={"http-equiv": "Content-Security-Policy"})
        assert [m["content"] for m in policies] == [CSP]
        assert not soup.find_all("script") and not select(html, "[style]")
        for el in soup.find_all(["link", "img"]):
            assert str(el.get("href") or el.get("src")).startswith("/"), name
    assert "font-src 'self'" in CSP
    urls = re.findall(r"url\(\s*['\"]?([^'\")]+)", files["site.css"].decode())
    assert any(u.startswith("/fonts/") for u in urls)
    assert all(u.startswith("/") and u.lstrip("/") in files for u in urls)


@pytest.mark.spec("WWW-007.b")
@pytest.mark.parametrize(
    ("addition", "named"),
    [
        (
            '<link rel="stylesheet" href="https://fonts.example.com/inter.css">',
            "https://fonts.example.com/inter.css",
        ),
        ("<script>console.log(1)</script>", "<script>"),
        ('<a href="/" onclick="x()">x</a>', "onclick="),
    ],
    ids=["font", "script", "onclick"],
)
def test_a_third_party_asset_fails_the_build(tmp_path: Path, addition: str, named: str) -> None:
    sources = tmp_path / "site"
    shutil.copytree(SOURCES, sources)
    template = sources / "templates" / "404.html"
    template.write_text(template.read_text().replace("<h1>", addition + "\n      <h1>", 1))
    with pytest.raises(BuildError) as failure:
        render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources))
    assert "404.html: " in str(failure.value) and named in str(failure.value)


def test_css_from_another_origin_fails(tmp_path: Path) -> None:
    sources = tmp_path / "site"
    shutil.copytree(SOURCES, sources)
    css = sources / "static" / "site.css"
    css.write_text('@import url("https://fonts.example.com/x.css");\n' + css.read_text())
    with pytest.raises(BuildError, match=r"site\.css: loads https://fonts\.example\.com/x\.css"):
        render(_inputs(tmp_path, sources=sources))


# ── WWW-008 structure ─────────────────────────────────────────────────────────
@pytest.mark.spec("WWW-008.a")
def test_structure_of_every_page(tmp_path: Path) -> None:
    files = render(_standard(tmp_path))
    for name in (n for n in files if n.endswith(".html")):
        html = _page(files, name)
        soup = parse(html)
        assert soup.html is not None and soup.html["lang"] == "en"
        one(html, "h1")
        for landmark in ("header", "nav", "main", "footer"):
            one(html, landmark)
        first = soup.find_all(["a", "button", "input", "select", "textarea"])[0]
        assert first["href"] == "#main" and one(html, "main")["id"] == "main"
        nav = {attr(a, "href") for a in select(one(html, "nav"), "a")}
        assert {"/", "/#install", "/docs/", "/changelog/"} <= nav, name


# ── WWW-012 docs, WWW-013 links to them ──────────────────────────────────────
FIRST = "# First\n\nThe first one, in short.\n\n## Begin here\n\nText.\n"
SECOND = (
    "# Second\n\nThe second one, in short.\n\n## Make the key {#key}\n\nSteps.\n\n"
    "## What the warnings mean\n\n### `Refused` key\n\nMore.\n"
)


def _docs(tmp: Path, articles: dict[str, str], order: list[str] | None = None) -> Path:
    sources = tmp / "site"
    shutil.copytree(SOURCES, sources)
    shutil.rmtree(sources / "docs")
    (sources / "docs").mkdir()
    for name in ("base.html", "_macros.html"):  # these link to articles left out here
        template = sources / "templates" / name
        linked = re.sub(r'href="/docs/[a-z-]+/"', 'href="/docs/"', template.read_text("utf-8"))
        template.write_text(linked, "utf-8")
    listed = ", ".join(f'"{s}"' for s in (order if order is not None else list(articles)))
    (sources / "docs" / "docs.toml").write_text(f"articles = [{listed}]\n", encoding="utf-8")
    for slug, body in articles.items():
        (sources / "docs" / f"{slug}.md").write_text(body, encoding="utf-8")
    return sources


@pytest.mark.spec("WWW-012.a")
def test_docs_index_and_articles(tmp_path: Path) -> None:
    sources = _docs(tmp_path, {"first": FIRST, "second": SECOND})
    files = render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources))
    index = _page(files, "docs/index.html")
    items = select(index, "[data-article]")
    assert [attr(i, "data-article") for i in items] == ["first", "second"]
    assert [text(one(i, "h2")) for i in items] == ["First", "Second"]
    assert texts(index, "[data-summary]") == [
        "The first one, in short.",
        "The second one, in short.",
    ]
    assert [attr(one(i, "a"), "href") for i in items] == ["/docs/first/", "/docs/second/"]
    page = _page(files, "docs/second/index.html")
    assert text(one(page, "h1")) == "Second"
    assert [attr(h, "id") for h in select(page, "[data-article] h2, [data-article] h3")] == [
        "key",
        "what-the-warnings-mean",
        "refused-key",
    ]
    steps = {attr(a, "href") for a in select(page, "[data-docs-nav] a")}
    assert {"/docs/first/", "/docs/second/", "#key", "#what-the-warnings-mean"} <= steps
    assert "{#key}" not in page


@pytest.mark.spec("WWW-015.a")
def test_every_page_links_to_the_privacy_policy(tmp_path: Path) -> None:
    files = render(_inputs(tmp_path, record("1.0.0", "stable")))
    pages = [name for name in files if name.endswith(".html")]
    assert "docs/privacy/index.html" in pages
    for name in pages:
        links = {attr(a, "href") for a in select(_page(files, name), "footer a")}
        assert "/docs/privacy/" in links, name
    policy = _page(files, "docs/privacy/index.html")
    assert text(one(policy, "h1")) == "Privacy policy"
    assert "autodo: the Android app" in policy
    asked = {attr(a, "href") for a in select(policy, "[data-article] a")}
    assert "https://github.com/hongaar/autodo/issues" in asked


@pytest.mark.spec("WWW-012.a")
def test_the_real_docs_build() -> None:
    files = render(Inputs(sources=SOURCES, changelog=None, app=APP))
    assert "docs/calendar-feed/index.html" in files
    assert 'id="tailscale-key"' in _page(files, "docs/calendar-feed/index.html")


@pytest.mark.spec("WWW-012.b")
@pytest.mark.parametrize(
    ("articles", "order", "named"),
    [
        ({"first": FIRST}, ["first", "gone"], "lists 'gone', but docs/gone.md doesn't exist"),
        ({"first": FIRST, "stray": FIRST}, ["first"], "doesn't list stray"),
        ({"first": "No title here.\n"}, None, "docs/first.md: the first line must be '# Title'"),
        ({"first": FIRST + "\n## Begin here\n"}, None, "two headings have the id 'begin-here'"),
    ],
)
def test_docs_that_dont_add_up(
    tmp_path: Path, articles: dict[str, str], order: list[str] | None, named: str
) -> None:
    sources = _docs(tmp_path, articles, order)
    out = tmp_path / "out"
    with pytest.raises(BuildError, match=re.escape(named)):
        from tools.site import build

        build(out, _inputs(tmp_path, record("1.0.0", "stable"), sources=sources))
    assert not out.exists()


@pytest.mark.spec("WWW-012.c")
def test_an_article_loads_nothing(tmp_path: Path) -> None:
    body = FIRST + "\nA <script>alert(1)</script> and ![x](https://example.com/x.png).\n"
    sources = _docs(tmp_path, {"first": body})
    page = _page(
        render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources)),
        "docs/first/index.html",
    )
    assert "&lt;script&gt;" in page
    assert not parse(page).find_all(["script", "img"])


# ── WWW-014 docs that follow your choices ─────────────────────────────────────
CHOICES = (
    "# First\n\nIn short.\n\n::: choose Services\n- [always] **Me**: always.\n"
    "- [x] ollama: **Ollama**: search.\n- [ ] bridge: **Bridge**: mail.\n:::\n\n"
)
TIED = (
    "::: with bridge\n## Log in {#login}\n\nSteps.\n:::\n\n"
    "```\na: 1\n::: with bridge\nb: <2>\n:::\n```\n"
)


@pytest.mark.spec("WWW-014.b")
def test_choices_are_plain_checkboxes(tmp_path: Path) -> None:
    sources = _docs(tmp_path, {"first": CHOICES + TIED})
    page = _page(
        render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources)),
        "docs/first/index.html",
    )
    boxes = select(one(page, "[data-choices]"), "label input[type=checkbox]")
    state = [(b.get("id"), b.has_attr("checked"), b.has_attr("disabled")) for b in boxes]
    assert state == [
        (None, True, True),
        ("with-ollama", True, False),
        ("with-bridge", False, False),
    ]
    link, section, lines = select(page, "[data-with=bridge]")
    assert attr(one(link, "a"), "href") == "#login"
    assert text(one(section, "h2")) == "Log in"
    assert lines.get_text() == "b: <2>\n"
    assert ":::" not in page
    assert not parse(page).find_all("script")


@pytest.mark.spec("WWW-014.c")
@pytest.mark.parametrize(
    ("body", "named"),
    [
        ("::: with cloud\nText.\n:::\n", "docs/first.md: '::: with cloud' names no choice"),
        ("::: with bridge\nText.\n", "docs/first.md: '::: with bridge' is never closed"),
        ("```\n::: with bridge\nb\n```\n", "docs/first.md: '::: with bridge' is never closed"),
        ("Text.\n\n:::\n", "docs/first.md: ':::' opens or closes nothing"),
        ("::: choose More\n- [y] cloud\n:::\n", "docs/first.md: '- [y] cloud' is not a choice"),
        ("::: choose More\n- [x] bridge: **B**: b\n:::\n", "two choices are called 'bridge'"),
        (
            "::: choose More\n- [x] cloud: **C**: c\n:::\n",
            "site.css: no rule hides [data-with=cloud]",
        ),
    ],
)
def test_choices_that_dont_add_up(tmp_path: Path, body: str, named: str) -> None:
    from tools.site import build

    sources = _docs(tmp_path, {"first": CHOICES + body})
    out = tmp_path / "out"
    with pytest.raises(BuildError, match=re.escape(named)):
        build(out, _inputs(tmp_path, record("1.0.0", "stable"), sources=sources))
    assert not out.exists()


# ── WWW-016 long code blocks ──────────────────────────────────────────────────
@pytest.mark.spec("WWW-016.a")
def test_a_long_block_starts_closed(tmp_path: Path) -> None:
    body = "# First\n\nIn short.\n\n```fold Show <it>\na <b>\n```\n\n```\nshort\n```\n"
    sources = _docs(tmp_path, {"first": body})
    page = _page(
        render(_inputs(tmp_path, record("1.0.0", "stable"), sources=sources)),
        "docs/first/index.html",
    )
    fold = one(page, "details")
    assert not fold.has_attr("open")
    assert text(one(fold, "summary")) == "Show <it>"
    folded, short = parse(page).find_all("code")
    assert folded.find_parent("details") is not None and folded.get_text() == "a <b>\n"
    assert short.find_parent("details") is None and short.get_text() == "short\n"


@pytest.mark.spec("WWW-013.a")
def test_links_from_the_app_are_checked(tmp_path: Path) -> None:
    sources = _docs(tmp_path, {"first": FIRST, "second": SECOND})
    app = tmp_path / "app"
    app.mkdir()
    (app / "sheet.tsx").write_text(
        'const KEY = "https://autodo.now/docs/second#key";\n'
        'const BAD = "https://autodo.now/docs/second#nope";\n',
        encoding="utf-8",
    )
    (app / "texts.json").write_text('{"x": "See autodo.now/docs/missing"}\n', encoding="utf-8")
    inputs = _inputs(tmp_path, record("1.0.0", "stable"), sources=sources)
    with pytest.raises(BuildError) as failed:
        render(
            Inputs(inputs.sources, inputs.changelog, inputs.releases, inputs.launcher, app=(app,))
        )
    message = str(failed.value)
    assert (
        "sheet.tsx:2: links to autodo.now/docs/second#nope, but that article has no #nope"
        in message
    )
    assert "texts.json:1: links to autodo.now/docs/missing, but there is no such article" in message
    assert "sheet.tsx:1" not in message


@pytest.mark.spec("WWW-013.a")
def test_the_apps_own_links_are_fine() -> None:
    assert app_links(APP), "the app links to the docs somewhere"
    render(Inputs(sources=SOURCES, changelog=None, app=APP))


# ── WWW-009 deploy workflow ───────────────────────────────────────────────────
WORKFLOW = ROOT / ".github/workflows/site.yml"


@pytest.mark.spec("WWW-009.a")
def test_workflow_contract() -> None:
    from tools.site.workflow import check_workflow

    assert check_workflow(WORKFLOW) == []


@pytest.mark.spec("WWW-009.b")
@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        ("  workflow_call:\n", "  workflow_call:\n  pull_request:\n", "trigger pull_request"),
        (
            "  workflow_call:\n",
            "  workflow_call:\n  pull_request_target:\n",
            "trigger pull_request_target",
        ),
        ("  contents: read\n", "  contents: write\n", "permission contents: write"),
        ("if: github.ref == 'refs/heads/main'", "if: true", "refs/heads/main"),
        ("    branches: [main]\n", "    branches: [main, next]\n", "push filter branches"),
        ("    branches: [main]\n", "", "push filter branches"),
        (
            '      - "site/**"\n',
            '      - "site/**"\n      - "backend/**"\n',
            "push filter path backend/**",
        ),
        ("    paths:\n", "    tags: [v*]\n    paths:\n", "push filter tags"),
        ("          rm -rf launcher\n", "", "launcher step"),
        ("          ref: main\n", "          fetch-depth: 1\n", "checkout step"),
    ],
    ids=[
        "pull_request",
        "pull_request_target",
        "contents-write",
        "any-ref",
        "push-other-branch",
        "push-any-branch",
        "push-other-path",
        "push-tags",
        "launcher-from-commit",
        "site-from-commit",
    ],
)
def test_other_triggers_fail_the_contract(tmp_path: Path, old: str, new: str, named: str) -> None:
    from tools.site.workflow import check_workflow

    source = WORKFLOW.read_text()
    assert old in source
    changed = tmp_path / "site.yml"
    changed.write_text(source.replace(old, new, 1))
    problems = check_workflow(changed)
    assert any(named in p for p in problems), problems


def test_the_site_and_the_app_share_one_icon() -> None:
    site = (SOURCES / "static" / "favicon.svg").read_bytes()
    assert site == (ROOT / "frontend" / "src" / "ui" / "favicon.svg").read_bytes()
    assert b"<script" not in site and b"href" not in site
