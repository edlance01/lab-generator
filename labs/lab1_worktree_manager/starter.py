"""
Lab 1 - Git Worktree Manager (STARTER)

Build a Python wrapper around `git worktree` that creates, lists, and
removes isolated working directories tied to feature branches -- the same
mechanism Claude Code Desktop uses under the hood in "Local worktree" mode
(see Figure 10.6 / Figure 10.20 in the source chapter).

Fill in every `raise NotImplementedError` below. Run this file directly
to try your implementation against a real throwaway git repo.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from labs.common.sandbox import create_sandbox_repo, new_scratch_dir


@dataclass
class Worktree:
    path: Path
    branch: str
    head: str


class WorktreeManager:
    """Wraps `git worktree` operations for a single repository."""

    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)

    def _run_git(self, *args: str) -> subprocess.CompletedProcess:
        """
        Run `git <args>` with cwd=self.repo_path.

        Use capture_output=True, text=True. Do NOT pass check=True --
        callers need to inspect .returncode / .stderr themselves rather
        than have this raise on failure.
        """
        raise NotImplementedError

    def create_worktree(self, branch: str, worktree_dir: Path) -> Worktree:
        """
        Create a new branch AND a worktree checked out to it, in one
        command:

            git worktree add -b <branch> <worktree_dir>

        Steps:
        1. Call self._run_git(...) with the command above.
           worktree_dir should be passed as a string (str(worktree_dir)).
        2. If result.returncode != 0, raise RuntimeError(result.stderr).
        3. Get the new worktree's short commit hash by running
           `git -C <worktree_dir> rev-parse --short HEAD` (a second
           self._run_git call, or a fresh subprocess.run with cwd=worktree_dir).
        4. Return Worktree(path=worktree_dir, branch=branch, head=<sha>).
        """
        raise NotImplementedError

    def list_worktrees(self) -> list[Worktree]:
        """
        Run `git worktree list --porcelain` and parse the output into
        Worktree objects.

        Porcelain output looks like this (blank-line separated blocks):

            worktree /path/to/hookhub
            HEAD 1f4813cabc...
            branch refs/heads/main

            worktree /path/to/vigilant-feistel
            HEAD b438f44de2...
            branch refs/heads/feature/animations

        Hints:
        - Split stdout on "\\n\\n" to get blocks.
        - Within a block, each line is "<key> <value>" (space-separated,
          value may itself contain spaces for the path).
        - Strip the "refs/heads/" prefix off the branch line.
        - A worktree in "detached HEAD" state has no "branch" line at
          all -- skip those or label branch="(detached)", your call.
        """
        raise NotImplementedError

    def remove_worktree(self, worktree_dir: Path, force: bool = False) -> None:
        """
        Run `git worktree remove <worktree_dir>` (append "--force" as a
        separate arg when force=True -- e.g. uncommitted changes exist).
        Raise RuntimeError(result.stderr) on failure.
        """
        raise NotImplementedError


def demo() -> None:
    """
    Wire the pieces together, mirroring the chapter's example:

    1. Create a sandbox repo (labs.common.sandbox.create_sandbox_repo()).
    2. Build a WorktreeManager for it.
    3. Create worktree "vigilant-feistel" for branch "feature/animations".
    4. Create worktree "zealous-jemison" for branch "feature/hooks-db".
    5. Print list_worktrees() -- you should see 3 entries: main + the two
       new ones.
    6. Remove "zealous-jemison".
    7. Print list_worktrees() again to confirm only 2 remain.

    Use labs.common.sandbox.new_scratch_dir() to get a directory to hold
    the worktree folders (keep them outside the repo itself).
    """
    raise NotImplementedError


if __name__ == "__main__":
    demo()
