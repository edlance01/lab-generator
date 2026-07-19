"""
Lab 1 - Git Worktree Manager (COMPLETE SOLUTION)

A Python wrapper around `git worktree` that creates, lists, and removes
isolated working directories tied to feature branches -- the same
mechanism Claude Code Desktop uses under the hood in "Local worktree" mode.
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
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
        )

    def create_worktree(self, branch: str, worktree_dir: Path) -> Worktree:
        result = self._run_git("worktree", "add", "-b", branch, str(worktree_dir))
        if result.returncode != 0:
            raise RuntimeError(result.stderr)

        head = subprocess.run(
            ["git", "-C", str(worktree_dir), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
        )
        if head.returncode != 0:
            raise RuntimeError(head.stderr)

        return Worktree(path=Path(worktree_dir), branch=branch, head=head.stdout.strip())

    def list_worktrees(self) -> list[Worktree]:
        result = self._run_git("worktree", "list", "--porcelain")
        if result.returncode != 0:
            raise RuntimeError(result.stderr)

        worktrees: list[Worktree] = []
        for block in result.stdout.strip().split("\n\n"):
            if not block.strip():
                continue
            fields: dict[str, str] = {}
            for line in block.splitlines():
                if " " in line:
                    key, _, value = line.partition(" ")
                    fields[key] = value
                else:
                    fields[line] = ""

            path = fields.get("worktree")
            head = fields.get("HEAD", "")[:7]
            branch_ref = fields.get("branch", "(detached)")
            branch = branch_ref.removeprefix("refs/heads/")

            if path:
                worktrees.append(Worktree(path=Path(path), branch=branch, head=head))

        return worktrees

    def remove_worktree(self, worktree_dir: Path, force: bool = False) -> None:
        args = ["worktree", "remove", str(worktree_dir)]
        if force:
            args.append("--force")
        result = self._run_git(*args)
        if result.returncode != 0:
            raise RuntimeError(result.stderr)


def demo() -> None:
    repo_path = create_sandbox_repo()
    scratch = new_scratch_dir()
    manager = WorktreeManager(repo_path)

    print(f"Sandbox repo: {repo_path}\n")

    animations_wt = manager.create_worktree("feature/animations", scratch / "vigilant-feistel")
    hooks_db_wt = manager.create_worktree("feature/hooks-db", scratch / "zealous-jemison")

    print("Created worktrees:")
    print(f"  {animations_wt}")
    print(f"  {hooks_db_wt}\n")

    print("All active worktrees:")
    for wt in manager.list_worktrees():
        print(f"  branch={wt.branch:<20} head={wt.head:<10} path={wt.path}")

    print(f"\nRemoving worktree at {hooks_db_wt.path} ...")
    manager.remove_worktree(hooks_db_wt.path)

    print("\nRemaining worktrees:")
    for wt in manager.list_worktrees():
        print(f"  branch={wt.branch:<20} head={wt.head:<10} path={wt.path}")


if __name__ == "__main__":
    demo()
