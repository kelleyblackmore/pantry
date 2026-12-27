#!/usr/bin/env python3
"""Run hadolint against the repo Dockerfile using absolute bind mounts."""

from __future__ import annotations

import subprocess  # fixed docker invocation, no shell  # nosec B404
import sys
from pathlib import Path

HADOLINT_IMAGE = (
    "docker.io/hadolint/hadolint:v2.17.0-debian@"
    "sha256:60a367c4f6679361127a2ab02bf783bbcea8f08bc6abc244416824423861c92b"
)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    dockerfile = root / "Dockerfile"
    config = root / ".hadolint.yaml"
    command = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{dockerfile}:/Dockerfile:ro",
        "-v",
        f"{config}:/hadolint.yaml:ro",
        HADOLINT_IMAGE,
        "hadolint",
        "-c",
        "/hadolint.yaml",
        "/Dockerfile",
    ]
    completed = subprocess.run(command, check=False)  # noqa: S603  # nosec B603
    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
