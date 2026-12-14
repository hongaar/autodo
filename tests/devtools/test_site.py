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

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "site"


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
        "install/index.html",
        "changelog/index.html",
        "404.html",
        "site.css",
        "fonts/fraunces.woff2",
        "fonts/dm-mono-400.woff2",
        "fonts/dm-mono-500.woff2",
        "favicon.svg",
    ):
        assert (out / name).is_file(), name
    for name in ("releases.json", "SHA256SUMS", ".nojekyll"):
        assert (out / name).is_file(), name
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


# ── WWW-002 home page ─────────────────────────────────────────────────────────
def _features_sources(tmp: Path) -> Path:
    sources = tmp / "site"
    shutil.copytree(SOURCES, sources)
    (sources / "features.toml").write_text(
        '[[feature]]\ntitle = "Alpha"\ntext = "In one-oh."\nsince = "1.0.0"\n'
        '[[feature]]\ntitle = "Beta"\ntext = "In one-one."\nsince = "1.1.0"\n'
        '[[feature]]\ntitle = "Gamma"\ntext = "Someday."\nsince = "planned"\n'
    )
    return sources


def _listed(home: str, which: str) -> list[str]:
    box = maybe(home, f"[data-features={which}]")
    return [] if box is None else [attr(f, "data-feature") for f in select(box, "[data-feature]")]


@pytest.mark.spec("WWW-002.a")
def test_features_follow_the_stable_release(tmp_path: Path) -> None:
    inputs = _inputs(
        tmp_path,
        record("1.0.0", "stable"),
        record("1.1.0-rc.1", "next"),
        sources=_features_sources(tmp_path),
    )
    home = _page(render(inputs), "index.html")
    assert _listed(home, "features") == ["Alpha"]
    assert _listed(home, "planned") == ["Beta", "Gamma"]
    assert text(one(home, "#features")) == "I do the filing. You get the two things that need you."
    assert text(one(home, "#planned")) == "Planned"


@pytest.mark.spec("WWW-002.b")
@pytest.mark.parametrize("records", [[record("1.0.0-rc.1", "next")], []], ids=["next-only", "none"])
def test_before_the_first_stable_release(tmp_path: Path, records: list[dict[str, object]]) -> None:
    inputs = _inputs(tmp_path, *records, sources=_features_sources(tmp_path))
    home = _page(render(inputs), "index.html")
    assert _listed(home, "features") == []
    assert _listed(home, "planned") == ["Alpha", "Beta", "Gamma"]
    notes = select(home, "[data-prerelease]")
    assert notes and all("no stable release yet" in text(n) for n in notes)
    assert all("/install/" in {attr(a, "href") for a in select(n, "a")} for n in notes)
    assert maybe(home, "[data-install]") is None
    assert "| sh" not in text(home) and "| iex" not in text(home)
    if records:
        assert all("1.0.0-rc.1" in text(n) for n in notes)


@pytest.mark.spec("WWW-002.c")
def test_install_snippet_and_how_it_works(tmp_path: Path) -> None:
    home = _page(render(_standard(tmp_path)), "index.html")
    install = select(home, "[data-install]")[0]
    assert text(one(install, "[data-os=linux] [data-command]")) == (
        "curl -fsSL https://autodo.now/install.sh | sh"
    )
    assert text(one(install, "[data-os=windows] [data-command]")) == (
        "irm https://autodo.now/install.ps1 | iex"
    )
    radios = select(install, "input[type=radio]")
    assert len(radios) == 2 and len({attr(r, "name") for r in radios}) == 1
    for radio in radios:
        assert text(one(install, f"label[for={attr(radio, 'id')}]")) in {"Linux", "Windows"}
    assert not parse(home).find_all("script")
    steps = select(home, "[data-steps] [data-step]")
    assert len(steps) == 3 and all(text(s) for s in steps)
    links = {attr(a, "href") for a in select(install, "a")}
    assert "/install/" in links and "/changelog/" in links


@pytest.mark.spec("WWW-002.d")
def test_features_in_a_preview(tmp_path: Path) -> None:
    sources = tmp_path / "site"
    shutil.copytree(SOURCES, sources)
    (sources / "features.toml").write_text(
        '[[feature]]\ntitle = "Early"\ntext = "In a preview."\nsince = "1.0.0-rc.2"\n'
        '[[feature]]\ntitle = "Later"\ntext = "Someday."\nsince = "planned"\n'
    )
    home = _page(
        render(_inputs(tmp_path, record("1.0.0-rc.3", "next"), sources=sources)), "index.html"
    )
    assert _listed(home, "features") == ["Early"]
    assert _listed(home, "planned") == ["Later"]


@pytest.mark.spec("WWW-002.e")
def test_the_newest_releases_notes(tmp_path: Path) -> None:
    home = _page(render(_standard(tmp_path)), "index.html")
    latest = one(home, "[data-latest]")
    assert attr(latest, "data-latest") == "1.1.0-rc.2"
    words = text(latest)
    assert "1.1.0-rc.2" in words and "Preview" in words
    assert "You can now pin a todo to the top of Home." in words
    assert "Mail from a long thread" not in words and "sorts your mailbox" not in words
    assert "/changelog/#v1.1.0-rc.2" in {attr(a, "href") for a in select(latest, "a")}


# ── WWW-003 install page ──────────────────────────────────────────────────────
@pytest.mark.spec("WWW-003.a")
def test_install_upgrade_remove_and_verify(tmp_path: Path) -> None:
    files = render(_standard(tmp_path))
    page = _page(files, "install/index.html")
    for os_ in ("linux", "wsl2"):
        assert "curl -fsSL https://autodo.now/install.sh | sh" in text(
            one(page, f"[data-os={os_}]")
        )
    assert "irm https://autodo.now/install.ps1 | iex" in text(one(page, "[data-os=windows]"))
    manage = text(one(page, "[data-manage]"))
    for command in ("autodo upgrade", "autodo rollback", "autodo uninstall"):
        assert command in manage
    verify = text(one(page, "[data-verify]"))
    assert "sha256sum -c" in verify and "https://autodo.now/SHA256SUMS" in verify
    digest = json.loads(files["releases.json"])["channels"]["stable"]["digest"]
    assert f"cosign verify ghcr.io/hongaar/autodo@{digest}" in verify
    assert f"--certificate-identity {SIGNER}" in verify
    assert (
        SIGNER == "https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main"
    )
    assert "--certificate-oidc-issuer https://token.actions.githubusercontent.com" in verify


@pytest.mark.spec("WWW-003.c")
def test_windows_with_wslc(tmp_path: Path) -> None:
    page = _page(render(_standard(tmp_path)), "install/index.html")
    section = one(page, "[data-os=windows]")
    assert maybe(section, "#windows") is not None
    words = text(section)
    assert "WSL 3.0.5 or later" in words
    assert "no Docker Desktop" in words
    assert "irm https://autodo.now/install.ps1 | iex" in words
    verify = text(one(page, "[data-verify]"))
    assert "Get-FileHash" in verify and "autodo.ps1" in verify
    assert "https://autodo.now/SHA256SUMS" in verify


@pytest.mark.spec("WWW-003.c")
def test_windows_preview_passes_the_channel(tmp_path: Path) -> None:
    files = render(_inputs(tmp_path, record("1.1.0-rc.1", "next")))
    words = text(one(_page(files, "install/index.html"), "[data-os=windows]"))
    assert "install.ps1))) --channel next" in words


@pytest.mark.spec("WWW-003.b")
def test_no_launcher_yet(tmp_path: Path) -> None:
    files = render(_standard(tmp_path, launcher=False))
    for name in ("index.html", "install/index.html"):
        assert "| sh" not in text(_page(files, name)), name
    manual = text(one(_page(files, "install/index.html"), "[data-manual]"))
    assert "docker run" in manual and "podman run" in manual and "ghcr.io/hongaar/autodo" in manual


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
    assert len(pages) == 4
    for name in pages:
        html = _page(files, name)
        soup = parse(html)
        policies = soup.find_all("meta", attrs={"http-equiv": "Content-Security-Policy"})
        assert [m["content"] for m in policies] == [CSP]
        assert not soup.find_all("script") and not select(html, "[style]")
        for el in soup.find_all(["link", "img"]):
            assert str(el.get("href") or el.get("src")).startswith("/"), name
    assert "font-src 'self'" in CSP
    fonts = re.findall(r"url\(\s*['\"]?([^'\")]+)", files["site.css"].decode())
    assert fonts and all(u.startswith("/fonts/") and u.lstrip("/") in files for u in fonts)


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
        assert {"/", "/install/", "/changelog/"} <= nav, name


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
