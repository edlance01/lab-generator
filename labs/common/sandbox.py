"""Shared setup used by every lab: a throwaway git repo to experiment on.

None of the labs are about *this* file, it just gives every lab the same
starting point: a real git repository named "hookhub" with one commit on
`main`, mirroring the sample repo used throughout the source chapter.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


def _run(repo_path: Path, *args: str) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr}")
    return result


def create_sandbox_repo(parent_dir: Path | None = None) -> Path:
    """Create a small git repo with one commit on `main` and return its path."""
    parent_dir = Path(parent_dir) if parent_dir else Path(tempfile.mkdtemp(prefix="labgen_"))
    repo_path = parent_dir / "hookhub"
    repo_path.mkdir(parents=True, exist_ok=True)

    _run(repo_path, "init", "-b", "main")
    _run(repo_path, "config", "user.name", "Lab Student")
    _run(repo_path, "config", "user.email", "student@example.com")

    (repo_path / "app.py").write_text(
        "def homepage() -> str:\n"
        "    return 'Welcome to HookHub'\n"
    )
    (repo_path / "README.md").write_text("# HookHub\n\nA directory of Claude Code hooks.\n")

    _run(repo_path, "add", ".")
    _run(repo_path, "commit", "-m", "initial project setup")

    return repo_path


def new_scratch_dir(prefix: str = "labgen_") -> Path:
    """A fresh empty directory outside the repo, used to hold worktrees."""
    return Path(tempfile.mkdtemp(prefix=prefix))
