# ADR 0019: A household server with remote clients

- Status: accepted (owner approval 2026-12-13, [docs/server/plan.md](../server/plan.md))
- Date: 2026-12-10
- Amends: [ADR 0005](0005-container-runtime.md) (network), [ADR 0006](0006-vault-encryption.md) (key slots),
  [ADR 0013](0013-releases-and-distribution.md) (images)

## Context
autodo runs as one container per person on a laptop, reachable on localhost or, opt-in, the LAN (P1, ADR 0005).
The owner wants it on an always-on Synology NAS, used from a phone anywhere and from desktops, with a native
Android client on Google Play. Proton Bridge must keep working. The findings behind this decision are in
[docs/server/plan.md](../server/plan.md).

## Options
1. Keep laptops as the only place autodo runs, and share data between laptops through cloud storage (ADR 0007).
2. **One instance per household on an always-on machine, reached over the LAN or a private network, with the
   web frontend as the one UI on every client.**
3. A public endpoint (reverse proxy, port forward or tunnel) with stronger login.

## Decision
Option 2.
- **Server.** The unchanged image runs in Docker on the NAS (Container Manager), holds the write lease for good
  and runs every job. Each person is a user of that instance. Laptops may still run their own instance, alone
  or as a read-only replica (ADR 0007).
- **Proton Bridge** runs headless in its own container next to autodo, built by autodo's release pipeline from
  Proton's unmodified source and signed like the app image. autodo reaches it by container name and pins its
  certificate. Bridge stays outside the autodo image. A second image that autodo ships is new for P1 ("a single
  container image") and P14 (mail bridges are host services), so the `constitution:` change below covers it too.
  Bridge is GPL-3.0: the release publishes the image's Containerfile and the Proton tag it was built from.
- **Network.** Clients reach the instance over the LAN or a private network that the household controls
  (Tailscale, with `tailscale serve` for a publicly trusted certificate). Never over the public
  internet. Certificate names in the public Certificate Transparency logs carry no household name. This needs
  a `constitution:` change of P1.
- **Setups.** Both are first-class: one instance per household on an always-on machine (recommended), or one per
  person on a laptop.
- **Devices.** A phone pairs by QR code and gets a vault key slot wrapped by a device secret that its hardware
  keystore protects; the phone sends that secret only to unlock, so it unlocks the vault and signs in the way a
  password does. A restarted instance stays locked until
  a user or a paired device unlocks it.
- **Clients.** The web frontend is the only UI. Desktops use it in a browser or installed as a web app. The
  Android app is a native shell whose WebView loads the paired server's own frontend, adding pairing, biometric
  unlock, notifications, sharing, downloads and camera scanning through a small versioned bridge.
- **Notifications** never pass through a backend run by autodo: the app checks periodically first, and
  UnifiedPush or Web Push with the instance's own keys may follow.
- **Hardware.** The household's NAS is an x86_64 Synology (DS224+), so the image stays `linux/amd64`.

## Consequences
- One `constitution:` change: P1 from "LAN" to "LAN or a private network", and P1 and P14 allow the signed
  Bridge image next to the app image. WEB-002, WEB-004 and the certificate host names follow.
- The roadmap's key decision and `docs/architecture.md` change from "one container per person per laptop" to
  "one instance per household, on an always-on machine or a laptop" once stage 1 ships.
- The vault gains device slots; removing a device does not rotate the data key, as for users.
- Kotlin and the Android toolchain join the stack (an amendment to ADR 0004), and the release pipeline gains a
  signed Android build and a Play listing.
- Proton does not support Bridge in a container or on ARM. A Bridge that falls behind Proton's minimum version
  stops mail until its image is bumped.
- A household whose NAS restarts gets no mail checks until someone unlocks it.
