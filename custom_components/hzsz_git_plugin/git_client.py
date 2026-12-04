"""Run Git in the executor without a Python package dependency."""

import os
import subprocess
from pathlib import Path
from urllib.parse import quote


def authenticated_url(
    repo_url: str, username: str | None, password: str | None
) -> str:
    """Insert escaped credentials into an HTTP(S) Git URL."""
    if (username or password) and repo_url.startswith(("http://", "https://")):
        protocol, rest = repo_url.split("://", 1)
        user_part = quote(username or "", safe="")
        pass_part = quote(password or "", safe="")
        return f"{protocol}://{user_part}:{pass_part}@{rest}"
    return repo_url


def run_git(*args: str | Path, timeout: int) -> str:
    """Run a non-interactive Git command and return its output."""
    result = subprocess.run(
        ["git", "-c", "protocol.ext.allow=never", *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"},
        check=True,
        timeout=timeout,
    )
    return result.stdout
