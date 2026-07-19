"""
Lab 3 - Merge Coordinator (STARTER)

The chapter's final step brings three independently developed branches
back together: a temporary integration branch (project/hookhub-merge) is
created, each feature branch is merged into it one at a time, a real merge
conflict shows up and gets resolved, and only AFTER local testing does the
result get promoted into project/hookhub (Figures 10.28-10.34).

This lab reproduces that exact workflow: create an integration branch,
merge feature branches into it one at a time, detect (rather than blindly
force) conflicts, run a validation gate, and only then promote to the
target branch.

Fill in the `raise NotImplementedError` sections below.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from labs.common.sandbox import create_sandbox_repo, new_scratch_dir
from labs.lab1_worktree_manager.solution import WorktreeManager

# Git's two-letter porcelain status codes that mean "this file has an
# unresolved merge conflict".
CONFLICT_STATUS_CODES = {"UU", "AA", "DD", "AU", "UA", "DU", "UD"}


@dataclass
class MergeResult:
    branch: str
    success: bool
    conflicted_files: list[str] = field(default_factory=list)


class MergeCoordinator:
    """Merges feature branches into a temporary integration branch, then
    promotes the result to a target branch only if everything merged
    cleanly and validation passed."""

    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        self.integration_branch: str | None = None

    def _run_git(self, *args: str) -> subprocess.CompletedProcess:
        """Same helper as Lab 1: run `git <args>` with cwd=self.repo_path,
        capture_output=True, text=True, and do NOT set check=True."""
        raise NotImplementedError

    def create_integration_branch(self, base_branch: str, integration_name: str) -> None:
        """
        Create and check out a fresh branch from base_branch:
            git checkout -b <integration_name> <base_branch>
        Raise RuntimeError(result.stderr) on failure.
        Store the name on self.integration_branch when it succeeds --
        later methods use it to guard against calling them out of order.
        """
        raise NotImplementedError

    def merge_branch(self, branch: str) -> MergeResult:
        """
        Merge `branch` into the currently checked-out integration branch:
            git merge --no-ff -m "Merge <branch>" <branch>

        If it succeeds (returncode == 0): return MergeResult(branch, True).

        If it fails:
        1. Run `git status --porcelain` to find conflicted files. Each
           line looks like "<XY> <path>" where XY is a two-letter status
           code. A file is conflicted if XY is in CONFLICT_STATUS_CODES.
        2. Abort the merge so the repo is left clean for the next
           operation: `git merge --abort`.
        3. Return MergeResult(branch, False, conflicted_files=[...]).

        Do NOT raise on a conflict -- a conflict is an expected, reportable
        outcome, not a bug in this function. Only raise RuntimeError for
        genuinely unexpected git failures (e.g. the branch doesn't exist --
        you can detect that because `git status --porcelain` comes back
        with no conflict markers at all after a non-zero exit).
        """
        raise NotImplementedError

    def validate(self, check_fn: Callable[[Path], bool]) -> bool:
        """
        Run a caller-supplied validation callable against self.repo_path
        and return its result. This simulates the chapter's "start the
        dev server and compare it to the original implementation" step --
        here it's just a Python function so the lab stays self-contained.
        """
        raise NotImplementedError

    def promote_to(self, target_branch: str) -> None:
        """
        Merge the integration branch into target_branch:
        1. git checkout <target_branch>
        2. git merge --no-ff -m "Merge <integration_branch> into <target_branch>" <integration_branch>
        Raise RuntimeError if either step fails. This should be the LAST
        step, and callers are expected to have already confirmed every
        merge_branch() call succeeded and validate() returned True --
        this method does not check that for you.
        """
        raise NotImplementedError


def demo() -> None:
    """
    Reproduce the chapter's merge scenario, including a real conflict:

    1. Build a sandbox repo + WorktreeManager.
    2. Create three feature branches/worktrees (like Lab 2), where TWO of
       them edit the SAME line of app.py differently (guarantees a
       conflict) and one touches an unrelated new file (no conflict).
       Commit each.
    3. Build a MergeCoordinator and create_integration_branch("main",
       "project/hookhub-merge").
    4. merge_branch() the non-conflicting branch first -- confirm success.
    5. merge_branch() the two conflicting branches -- the second one
       should report success=False with app.py in conflicted_files.
    6. Print a clear summary of what merged and what didn't.
    7. Only call validate(...) and promote_to("main") if every branch
       merged successfully. In this demo it won't be, on purpose --
       print a message explaining that the conflicting branch needs
       manual resolution before promotion, mirroring the chapter's
       "Claude proposes edits, we approve them" step.
    """
    raise NotImplementedError


if __name__ == "__main__":
    demo()
