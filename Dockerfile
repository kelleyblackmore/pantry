# syntax=docker/dockerfile:1
# Digest for python:3.15-slim as of 2026-12-27:
#   docker buildx imagetools inspect python:3.15-slim

FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS build
ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir . \
 && /opt/venv/bin/pip uninstall -y pip setuptools

FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a
ARG VERSION=0.1.0
ARG REVISION=0000000000000000000000000000000000000000
# revision is the git commit SHA passed at build time
# hadolint ignore=DL3055
LABEL org.opencontainers.image.source="https://github.com/kelleyblackmore/pantry" \
      org.opencontainers.image.revision=$REVISION \
      org.opencontainers.image.version=$VERSION
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PANTRY_HOME=/data
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
 && mkdir /data \
 && chown 10001:10001 /data \
 && python -m pip uninstall -y pip \
 && rm -rf /usr/local/lib/python3.15/site-packages/pip*
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
USER 10001
VOLUME /data
HEALTHCHECK --interval=30s --timeout=3s \
  CMD ["pantry", "--help"]
ENTRYPOINT ["pantry"]
CMD ["--help"]
