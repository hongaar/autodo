## 1. Tests

- [ ] 1.1 The fake `tailscaled` forwards a connection from its own process on request, instead of naming addresses for `whois`
- [ ] 1.2 Update the tests tagged `CAL-014.a`, `CAL-014.b` and `CAL-014.c` for the new check
- [ ] 1.3 Add a test tagged `CAL-014.d`: a burst of local requests is served and Tailscale is asked nothing

## 2. Code

- [ ] 2.1 Replace the `whois` lookup in the Tailscale adapter with the socket-owner check (design D1, D2)

## 3. Gate

- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes
