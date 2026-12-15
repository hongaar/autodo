## Why

The app explains setup steps it can't do itself (a Tailscale key, a Gmail app password, trusting Proton Bridge's
certificate) by pointing at a runbook in the repository, which people who use autodo can't open. autodo.now gets
a docs section written for them, and the app links straight to the article and step (#385).

## What Changes

- The site builds `/docs/` (an index) and `/docs/<article>/` from one Markdown file per article in `site/docs/`,
  in the order `site/docs/docs.toml` lists them. Every `##` and `###` heading gets an anchor.
- The build fails when a link in the app's own source (`frontend/src`, `backend/autodo`) or on the site names a
  docs article or anchor that doesn't exist.
- The navigation links the docs. The user parts of `docs/runbooks/` move to the articles.

## Capabilities

### Modified Capabilities
- `site/website`: WWW-001 and WWW-008 MODIFIED; WWW-012 and WWW-013 ADDED.

## Scenario IDs

| ID | |
|---|---|
| WWW-001.a | modified: the docs pages are written too |
| WWW-008.a | modified: the navigation links `/docs/` |
| WWW-012.a | added: an index and one page per article, with heading anchors |
| WWW-012.b | added: a docs source that doesn't add up fails the build |
| WWW-013.a | added: links from the app to a missing article or anchor fail the build |
| WWW-012.c | added: an article loads nothing and runs nothing |

## Constitution check

P1 (local first): the app only links to the site, it never calls it; nothing new leaves the machine. P2: the
articles use synthetic examples only. P9: specs first. No new outbound host and no LLM egress. Violates none.
