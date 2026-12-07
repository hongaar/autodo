## Where the volume lives

| Runtime | Volume directory | Deny pattern (Read, Edit, Write) |
|---|---|---|
| Docker Engine (rootful, Linux and WSL2) | `/var/lib/docker/volumes/<name>/` | `//var/lib/docker/volumes/autodo-state*/**` |
| Docker, rootless | `~/.local/share/docker/volumes/<name>/` | `~/.local/share/docker/volumes/autodo-state*/**` |
| Podman, rootless | `~/.local/share/containers/storage/volumes/<name>/` | `~/.local/share/containers/storage/volumes/autodo-state*/**` |
| Podman, rootful | `/var/lib/containers/storage/volumes/<name>/` | `//var/lib/containers/storage/volumes/autodo-state*/**` |
| Docker Desktop, seen from a WSL2 distro | `/mnt/wsl/docker-desktop-data/data/docker/volumes/<name>/` (older versions) | `//mnt/wsl/docker-desktop-data/data/docker/volumes/autodo-state*/**` |
| Docker Desktop, seen from a WSL2 distro | `/mnt/wsl/docker-desktop/docker-desktop-disk/data/docker/volumes/<name>/` (newer versions) | `//mnt/wsl/docker-desktop/**/volumes/autodo-state*/**` |

In Claude Code permission rules, `//` starts an absolute path and `~/` the home directory. `autodo-state*` covers
the volume and the launcher's pre-upgrade copies (`autodo-state-pre-<version>`). It doesn't cover throwaway
instances, whose volumes are `<instance>-state` (`autodo-test-state`, `autodo-e2e-123-state`).

Docker Desktop's internal layout has moved between versions. The two rows above are the known ones. The owner's
machine is the place to confirm them (open question below).

## Shell rules

Shell rules use word-boundary wildcards (`docker exec autodo *` matches `docker exec autodo sh` but not
`docker exec autodo-dev-app sh`). For each of `docker` and `podman`:

| Rule | Blocks |
|---|---|
| `Bash(<rt> exec autodo *)`, `Bash(<rt> exec * autodo *)` | a shell or command in the stable container, with or without flags |
| `Bash(<rt> cp autodo:/*)`, `Bash(<rt> cp * autodo:/*)` | copying files out of it |
| `Bash(<rt> volume * autodo-state*)` | `inspect`, `rm`, `export` and the rest on the volume and its copies |
| `Bash(<rt> run *autodo-state*)` | mounting the volume into another container |

Launcher, default instance: `Bash(autodo <cmd>*)` for `install`, `status`, `logs`, `start`, `stop`, `open`,
`upgrade`, `rollback`, `uninstall` and `self-update`. A throwaway instance is named in the environment
(`AUTODO_INSTANCE=autodo-test autodo install`), so these rules don't match it.

Shell rules are a second line, not a wall: another spelling (`sh -c`, a script, `--name` in another position)
gets past them. CLAUDE.md's rule ("never inspect, exec into, cp from or mount the `/state` volume of a real
instance") stays the primary guard, as it already is for `~/autodo-data`.

## Self-check

GRD-013 adds the list above to the required deny rules, and checks that `scripts/launcher-e2e` defaults
`INSTANCE` to a name other than `autodo`. GRD-006 stays as it is.

## Owner's machine

The owner's runtime reports `DockerRootDir` `/var/lib/docker`. With Docker Engine inside the WSL2 distro, the
volume is at `/var/lib/docker/volumes/autodo-state/`, which the first row covers. Docker Desktop reports the same
path, but that path is inside its own VM, and from the distro the files show up under `/mnt/wsl/docker-desktop…`,
which the last two rows cover. Either way the rules match this machine.
