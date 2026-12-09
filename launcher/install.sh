#!/bin/sh
# autodo installer (capability platform/launcher, LCH-001). https://autodo.now/install/
#
#   curl -fsSL https://autodo.now/install.sh | sh
#   curl -fsSL https://autodo.now/install.sh | sh -s -- --channel next --port 8443 --lan
#
# Checks the platform and the container runtime, downloads the `autodo` launcher, verifies it
# against SHA256SUMS, installs it to ~/.local/bin and runs `autodo install` with these arguments (or,
# when autodo is already installed, only updates the launcher). It installs nothing else on this computer.
set -eu

SITE=${AUTODO_SITE:-https://autodo.now}
BIN_DIR=${AUTODO_BIN_DIR:-$HOME/.local/bin}
INSTANCE=${AUTODO_INSTANCE:-autodo}
SETTINGS=${XDG_CONFIG_HOME:-$HOME/.config}/autodo/$INSTANCE.env
INSTALL_PAGE=https://autodo.now/install/
WORK=

die() {
  printf 'autodo installer: %s\n' "$*" >&2
  exit 1
}
cleanup() { if [ -n "$WORK" ]; then rm -rf "$WORK"; fi; }
trap cleanup EXIT

case $(uname -s) in
  Linux) ;;
  Darwin) die "macOS is not supported yet. autodo runs on Linux and on Windows through WSL2 ($INSTALL_PAGE)." ;;
  *) die "$(uname -s) is not supported. autodo runs on Linux and on Windows through WSL2 ($INSTALL_PAGE)." ;;
esac

runtime_ok() { command -v "$1" >/dev/null 2>&1 && "$1" info >/dev/null 2>&1; }
if [ -n "${AUTODO_RUNTIME:-}" ]; then
  case $AUTODO_RUNTIME in docker | podman) ;; *) die "AUTODO_RUNTIME must be docker or podman" ;; esac
  runtime_ok "$AUTODO_RUNTIME" || die "AUTODO_RUNTIME is $AUTODO_RUNTIME, but \`$AUTODO_RUNTIME info\` fails. Is it installed and running?"
elif ! runtime_ok docker && ! runtime_ok podman; then
  die "autodo runs in a container and needs docker or podman, installed and running. Install one first: $INSTALL_PAGE"
fi

fetch() { # name destination
  if [ -d "$SITE" ]; then
    cp "$SITE/$1" "$2" 2>/dev/null || return 1
  elif command -v curl >/dev/null 2>&1; then
    curl -fsSL --proto '=https' --tlsv1.2 -o "$2" "$SITE/$1" || return 1
  elif command -v wget >/dev/null 2>&1; then
    wget -q --https-only -O "$2" "$SITE/$1" || return 1
  else
    die "needs curl or wget"
  fi
}
sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d ' ' -f 1
  else
    shasum -a 256 "$1" | cut -d ' ' -f 1
  fi
}

WORK=$(mktemp -d)
fetch autodo "$WORK/autodo" || die "could not download the launcher from $SITE"
fetch SHA256SUMS "$WORK/SHA256SUMS" || die "could not download SHA256SUMS from $SITE"
want=$(awk '$2 == "autodo" || $2 == "*autodo" { print $1 }' "$WORK/SHA256SUMS")
if [ -z "$want" ] || [ "$(sha256 "$WORK/autodo")" != "$want" ]; then
  die "the downloaded launcher did not match its checksum in SHA256SUMS; nothing was installed"
fi

mkdir -p "$BIN_DIR"
cp "$WORK/autodo" "$BIN_DIR/.autodo.new.$$"
chmod 0755 "$BIN_DIR/.autodo.new.$$"
mv -f "$BIN_DIR/.autodo.new.$$" "$BIN_DIR/autodo"
printf 'Installed the autodo launcher as %s\n' "$BIN_DIR/autodo"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *)
    # shellcheck disable=SC2016 # $PATH is meant literally: it goes into the user's profile
    printf 'Note: %s is not on your PATH. Add it, for example in ~/.profile:\n  export PATH="%s:$PATH"\n' "$BIN_DIR" "$BIN_DIR"
    ;;
esac

if [ -f "$SETTINGS" ]; then
  # shellcheck disable=SC2016 # the backticks are meant literally: they quote commands in the message
  printf '%s is already installed; its launcher is now up to date. Use `autodo upgrade` for a newer version, `autodo start` to start it, or `autodo status`.\n' "$INSTANCE"
  exit 0
fi
exec "$BIN_DIR/autodo" install "$@"
