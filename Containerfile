# autodo container image (ADR 0005). Build stages:
#   base  Python 3.13 on Debian slim, shared by every stage
#   dev      development and CI environment; run it through scripts/dev, which mounts the repository only (GRD-010)
#   builder  a non-editable virtualenv of the app without dev dependencies
#   runtime  the production image (spec CTR-009, docs/runbooks/container.md); `--target runtime`
#
# Every image is pinned by digest. To bump one, update the digest and the tag comment together.

# python:3.13-slim-trixie
FROM docker.io/library/python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8

# node:22-trixie-slim
FROM docker.io/library/node@sha256:f0960f8dc047f358e3fb428f36ccba21732194fa5f0cac849f401e63e62fb9e6 AS node

# ghcr.io/astral-sh/uv:0.13.10
FROM ghcr.io/astral-sh/uv@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f AS uv

# Tailscale's own image, for its two programs only (change calendar-feed-tailscale D4).
# docker.io/tailscale/tailscale:v1.106.6
FROM docker.io/tailscale/tailscale@sha256:b6f00ab1c0a8423591e587847c58ac21f64c043fc644a161a7f85791dbd94f45 AS tailscale

FROM base AS dev
ARG UID=1000

# OCR (ADR 0015): OCRmyPDF with Tesseract's Dutch and English models, as in the runtime image.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates libatomic1 \
      ocrmypdf tesseract-ocr-nld tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/*

# PowerShell 7 for the contract tests of the Windows launcher twin (launcher-windows-wslc, design D4). Dev only:
# the runtime image has no PowerShell. Pinned by version and verified against the release's checksum.
ARG PWSH_VERSION=7.4.6
ARG PWSH_SHA256=6f6015203c47806c5cc444c19d8ed019695e610fbd948154264bf9ca8e157561
ENV DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 \
    POWERSHELL_TELEMETRY_OPTOUT=1 \
    POWERSHELL_UPDATECHECK=Off
RUN python -c "import urllib.request as u; u.urlretrieve('https://github.com/PowerShell/PowerShell/releases/download/v${PWSH_VERSION}/powershell-${PWSH_VERSION}-linux-x64.tar.gz', '/tmp/pwsh.tgz')" \
 && echo "${PWSH_SHA256}  /tmp/pwsh.tgz" | sha256sum -c - \
 && mkdir -p /opt/microsoft/powershell \
 && tar -xzf /tmp/pwsh.tgz -C /opt/microsoft/powershell \
 && chmod 0755 /opt/microsoft/powershell/pwsh \
 && ln -s /opt/microsoft/powershell/pwsh /usr/local/bin/pwsh \
 && rm /tmp/pwsh.tgz \
 && pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'

COPY --from=uv /uv /uvx /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

RUN useradd --create-home --uid "${UID}" --shell /bin/bash dev \
 && mkdir -p /opt/venv /opt/uv-cache /opt/node /opt/frontend /opt/node-global /opt/pre-commit /opt/ms-playwright /workspace \
 && chown -R dev:dev /opt /workspace

# Dependencies are baked in, so the gate runs without network (scripts/dev gate uses --network none).
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_CACHE_DIR=/opt/uv-cache \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PRE_COMMIT_HOME=/opt/pre-commit \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    OPENSPEC_TELEMETRY=0 \
    NPM_CONFIG_PREFIX=/opt/node-global \
    PATH=/opt/venv/bin:/opt/node-global/bin:$PATH

USER dev
WORKDIR /workspace

# Layers are ordered from rarely to often changed, so the CI layer cache (type=gha) stays warm: only the last
# layer depends on backend/ and README.md.

# Node packages (the pinned OpenSpec) live outside the mounted repository.
COPY --chown=dev:dev package.json package-lock.json /opt/node/
# The locked OpenSpec is also registered as a global package: `npx --no-install openspec` (gate and pre-commit)
# looks only in the project's node_modules, which a fresh checkout lacks, and in the global packages.
RUN npm ci --prefix /opt/node --no-audit --no-fund \
 && npm install -g --offline --no-audit --no-fund /opt/node/node_modules/@fission-ai/openspec

# The frontend's packages (ADR 0018) also live outside the mounted repository; the frontend gate links
# frontend/node_modules to them when a checkout has none (AUTODO_FRONTEND_MODULES).
COPY --chown=dev:dev frontend/package.json frontend/package-lock.json /opt/frontend/
RUN npm ci --prefix /opt/frontend --no-audit --no-fund
ENV AUTODO_FRONTEND_MODULES=/opt/frontend/node_modules

# Python dependencies from the lock file, without the project itself.
COPY --chown=dev:dev pyproject.toml uv.lock /workspace/
RUN uv sync --frozen --no-install-project

# Chromium for the UI tests; its version follows the playwright package in uv.lock.
USER root
RUN /opt/venv/bin/playwright install --with-deps chromium \
 && chown -R dev:dev /opt/ms-playwright \
 && rm -rf /var/lib/apt/lists/*
USER dev

# Pre-commit hook environments need a git repository to install into.
COPY --chown=dev:dev .pre-commit-config.yaml /workspace/
RUN git init -q /workspace && uv run --frozen --no-sync pre-commit install-hooks && rm -rf /workspace/.git

# An editable install of the project that points at /workspace/backend. The source is copied only to build the
# install and is shadowed by the bind-mounted repository at run time.
COPY --chown=dev:dev README.md LICENSE /workspace/
COPY --chown=dev:dev backend /workspace/backend
RUN uv sync --frozen && find /workspace -mindepth 1 -delete

ENV UV_OFFLINE=1 \
    UV_FROZEN=1
CMD ["bash"]


# The app (ADR 0018), built to static files in the web adapter. Only the built files go on:
# the runtime image holds no Node (UIX-022.b).
FROM node AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
RUN npm run build


FROM base AS builder
COPY --from=uv /uv /usr/local/bin/
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /build
COPY pyproject.toml uv.lock /build/
RUN uv sync --frozen --no-dev --no-install-project
COPY README.md LICENSE /build/
COPY backend /build/backend
COPY --from=frontend /build/backend/autodo/adapters/web/built /build/backend/autodo/adapters/web/built
RUN uv sync --frozen --no-dev --no-editable

# The production image (spec CTR-009). One container, one process tree under tini (ADR 0005).
FROM base AS runtime
# The release workflow passes the version from pyproject.toml (spec REL-001.c).
ARG AUTODO_VERSION
LABEL org.opencontainers.image.title="autodo" \
      org.opencontainers.image.version="${AUTODO_VERSION}" \
      org.opencontainers.image.source="https://github.com/hongaar/autodo" \
      org.opencontainers.image.licenses="AGPL-3.0-or-later"
# Local OCR (ADR 0015): Debian's OCRmyPDF, which brings Tesseract and Ghostscript, with Tesseract's
# Dutch and English models. It runs with Debian's own Python, outside the app's environment.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tini ca-certificates \
      ocrmypdf tesseract-ocr-nld tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/* \
 && ocrmypdf --version \
 && tesseract --list-langs | grep -qx nld \
 && tesseract --list-langs | grep -qx eng

# The official Proton Drive CLI (cloud storage driver proton_drive, change storage-drivers-sync D3),
# pinned by version and verified against its checksum. It is a standalone binary with Bun embedded, which
# must run without AVX too: a NAS's Celeron has none (scripts/smoke checks it).
ARG PROTON_DRIVE_CLI_VERSION=0.9.0
ARG PROTON_DRIVE_CLI_SHA256=4f66f984b6361084d46567b8f4fd4851f4271eb9f77e5d181e1eff3c8a332501
RUN python -c "import urllib.request as u; u.urlretrieve('https://proton.me/download/drive/cli/${PROTON_DRIVE_CLI_VERSION}/linux-x64/proton-drive', '/tmp/proton-drive')" \
 && echo "${PROTON_DRIVE_CLI_SHA256}  /tmp/proton-drive" | sha256sum -c - \
 && install -m 0755 /tmp/proton-drive /usr/local/bin/proton-drive \
 && rm /tmp/proton-drive

# Tailscale publishes the public calendar feed while it is on (CAL-009, constitution P1).
COPY --from=tailscale /usr/local/bin/tailscale /usr/local/bin/tailscaled /usr/local/bin/

# A new named volume copies this directory's owner and mode, so /state starts out private to the app user.
RUN groupadd --system --gid 10001 autodo \
 && useradd --system --uid 10001 --gid 10001 --home-dir /state --no-create-home --shell /usr/sbin/nologin autodo \
 && install -d -m 0700 -o 10001 -g 10001 /state

COPY --from=builder /opt/venv /opt/venv
COPY LICENSE THIRD_PARTY_NOTICES CHANGELOG.md /usr/share/doc/autodo/
ENV PATH=/opt/venv/bin:$PATH \
    AUTODO_DATA_DIR=/state \
    AUTODO_CONTAINER=1

USER 10001
EXPOSE 8443
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 CMD ["autodo", "healthcheck"]
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["autodo", "run"]
