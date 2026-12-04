# Security policy

autodo holds a household's mail, documents and finances, so security reports get priority.

## Reporting a vulnerability

Report it privately through GitHub: **Security → Report a vulnerability**
(<https://github.com/hongaar/autodo/security/advisories/new>). Please don't open a public issue or pull request.

Include what you found, how to reproduce it and what an attacker could do with it. Use synthetic data only.
Never send real mail, documents, bank data or secrets, yours or anyone else's.

You can expect a first reply within a week. Once a fix is released, the advisory is published with credit to
you, unless you prefer otherwise.

## Supported versions

Until 1.0 only the latest alpha gets fixes. From 1.0, the latest release on the `stable` channel does.

## Scope

In scope: the app and its container image, the `autodo` launcher, the vault and backup encryption, and the
guarantees in [docs/constitution.md](docs/constitution.md). Examples:
- data leaving the machine to a host no connection declares (P1)
- a hard identifier reaching an LLM provider unredacted (P5)
- an external effect that no adapter declares, or an irreversible one without approval (P3, P16)
- anything reachable from outside `127.0.0.1` without LAN access turned on

Out of scope: the security of a user's own machine, of LLM providers and of mail or storage providers.
