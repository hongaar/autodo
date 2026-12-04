"""A safe subset of Markdown for chat replies (CHT-014, chat-side-panel design D6).

The whole text is escaped first, so any HTML in a reply shows as text. Then blank-line paragraphs,
``- `` and ``1. `` lists, ``**bold**``, ```code``` and ``[text](/path)`` become HTML. Only links to
a path on this instance (a single leading ``/``) become links; any other link stays text.
"""

from __future__ import annotations

import re

from markupsafe import Markup, escape

_CODE = re.compile(r"`([^`\n]+)`")
_BOLD = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*")
_LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
_BULLET = re.compile(r"^\s*[-*]\s+(.*)$")
_NUMBER = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_INTERNAL = re.compile(r"^/(?!/)[A-Za-z0-9/_\-.?=&#%]*$")


def _link(match: re.Match[str]) -> str:
    label, target = match.group(1), match.group(2)
    # The target was escaped with the rest of the text; undo only the ampersand for the check.
    raw = target.replace("&amp;", "&")
    if _INTERNAL.match(raw):
        return f'<a href="{target}">{label}</a>'
    return match.group(0)


def _inline(line: str) -> str:
    """Inline markup on one already escaped line; code spans are left alone."""
    parts = _CODE.split(line)
    out: list[str] = []
    for index, part in enumerate(parts):
        if index % 2:
            out.append(f"<code>{part}</code>")
        else:
            out.append(_LINK.sub(_link, _BOLD.sub(r"<strong>\1</strong>", part)))
    return "".join(out)


def render(text: str) -> Markup:
    """The reply as safe HTML."""
    escaped = str(escape(text.replace("\r\n", "\n")))
    blocks: list[str] = []
    for block in re.split(r"\n\s*\n", escaped.strip()):
        lines = [line for line in block.split("\n") if line.strip()]
        if not lines:
            continue
        if all(_BULLET.match(line) for line in lines):
            items = "".join(f"<li>{_inline(_BULLET.sub(r'\1', line))}</li>" for line in lines)
            blocks.append(f"<ul>{items}</ul>")
        elif all(_NUMBER.match(line) for line in lines):
            items = "".join(f"<li>{_inline(_NUMBER.sub(r'\1', line))}</li>" for line in lines)
            blocks.append(f"<ol>{items}</ol>")
        else:
            blocks.append("<p>" + "<br>".join(_inline(line) for line in lines) + "</p>")
    return Markup("".join(blocks))  # noqa: S704 - built from escaped text only
