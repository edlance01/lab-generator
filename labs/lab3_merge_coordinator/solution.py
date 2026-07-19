"""
Lab 3 - Merge Coordinator (COMPLETE SOLUTION)

Creates a temporary integration branch, merges feature branches into it
one at a time, detects (rather than blindly force-resolving) conflicts,
runs a validation gate, and only then promotes the result to a target
branch.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from labs.common.sandbox import create_sandbox_repo, new_scratch_dir
from labs.lab1_worktree_manager.solution import WorktreeManager

CONFLICT_STATUS_CODES = {"UU", "AA", "DD", "AU", "UA", "DU", "UD"}


@dataclass
class MergeResult:
    branch: str
    success: bool
    conflicted_files: list[str] = field(default_factory=list)


class MergeCoordinator:
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        self.integration_branch: str | None = None

    def _run_git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
        )

    def create_integration_branch(self, base_branch: str, integration_name: str) -> None:
        result = self._run_git("checkout", "-b", integration_name, base_branch)
        if result.returncode != 0:
            raise RuntimeError(result.stderr)
        self.integration_branch = integration_name

    def merge_branch(self, branch: str) -> MergeResult:
        result = self._run_git("merge", "--no-ff", "-m", f"Merge {branch}", branch)

        if result.returncode == 0:
            return MergeResult(branch=branch, success=True)

        status = self._run_git("status", "--porcelain")
        conflicted_files = [
            line[3:] for line in status.stdout.splitlines() if line[:2] in CONFLICT_STATUS_CODES
        ]

        if not conflicted_files:
            # Non-zero exit but no conflict markers -- something else went
            # wrong (e.g. unknown branch name). That's a real error.
            raise RuntimeError(f"git merge {branch} failed with no conflicts detected: {result.stderr}")

        abort = self._run_git("merge", "--abort")
        if abort.returncode != 0:
            raise RuntimeError(f"failed to abort conflicted merge of {branch}: {abort.stderr}")

        return MergeResult(branch=branch, success=False, conflicted_files=conflicted_files)

    def validate(self, check_fn: Callable[[Path], bool]) -> bool:
        return check_fn(self.repo_path)

    def promote_to(self, target_branch: str) -> None:
        checkout = self._run_git("checkout", target_branch)
        if checkout.returncode != 0:
            raise RuntimeError(checkout.stderr)

        merge = self._run_git(
            "merge", "--no-ff", "-m", f"Merge {self.integration_branch} into {target_branch}",
            self.integration_branch,
        )
        if merge.returncode != 0:
            raise RuntimeError(merge.stderr)


def demo() -> None:
    repo_path = create_sandbox_repo()
    scratch = new_scratch_dir()
    manager = WorktreeManager(repo_path)

    # Two branches deliberately edit the same line of app.py differently
    # -- this WILL conflict, on purpose, just like Figure 10.30 in the
    # chapter. The third branch only touches a new file, so it merges
    # cleanly.
    animations_wt = manager.create_worktree("feature/animations", scratch / "vigilant-feistel")
    (animations_wt.path / "app.py").write_text(
        "def homepage() -> str:\n"
        "    return 'Welcome to HookHub (with animations)'\n"
    )
    subprocess.run(["git", "-C", str(animations_wt.path), "add", "app.py"], check=True)
    subprocess.run(
        ["git", "-C", str(animations_wt.path), "commit", "-m", "feature: add animations"],
        check=True,
    )

    hero_wt = manager.create_worktree("feature/hero-redesign", scratch / "zealous-jemison")
    (hero_wt.path / "app.py").write_text(
        "def homepage() -> str:\n"
        "    return 'Supercharge Claude Code with powerful hooks'\n"
    )
    subprocess.run(["git", "-C", str(hero_wt.path), "add", "app.py"], check=True)
    subprocess.run(
        ["git", "-C", str(hero_wt.path), "commit", "-m", "feature: redesign hero copy"],
        check=True,
    )

    hooks_db_wt = manager.create_worktree("feature/hooks-db", scratch / "suspicious-bassi")
    (hooks_db_wt.path / "hooks_data.py").write_text(
        "HOOKS = [{'name': 'awesome-claude-code', 'stars': 17400}]\n"
    )
    subprocess.run(["git", "-C", str(hooks_db_wt.path), "add", "hooks_data.py"], check=True)
    subprocess.run(
        ["git", "-C", str(hooks_db_wt.path), "commit", "-m", "feature: add hooks database"],
        check=True,
    )

    print(f"Sandbox repo: {repo_path}\n")

    coordinator = MergeCoordinator(repo_path)
    coordinator.create_integration_branch("main", "project/hookhub-merge")
    print(f"Created integration branch: {coordinator.integration_branch}\n")

    results = [
        coordinator.merge_branch("feature/hooks-db"),
        coordinator.merge_branch("feature/animations"),
        coordinator.merge_branch("feature/hero-redesign"),
    ]

    print("Merge results:")
    for result in results:
        status = "OK" if result.success else "CONFLICT"
        print(f"  [{status}] {result.branch}", end="")
        if result.conflicted_files:
            print(f"  conflicted files: {result.conflicted_files}")
        else:
            print()

    all_clean = all(r.success for r in results)

    if not all_clean:
        print(
            "\nOne or more branches conflict with the integration branch.\n"
            "Per the chapter's workflow, this is where a human (or an agent,\n"
            "under supervision) resolves the conflict by hand before testing\n"
            "and promotion continue -- we do NOT auto-resolve it here."
        )

    # --- Now show the full success path: a second integration branch that
    # only pulls in the two branches that DID merge cleanly, validated and
    # promoted to main -- mirroring "Testing before pushing to
    # project/hookhub" from the chapter.
    print("\n--- Retrying with only the non-conflicting branches ---\n")

    clean_coordinator = MergeCoordinator(repo_path)
    clean_coordinator.create_integration_branch("main", "project/hookhub-merge-clean")
    clean_results = [
        clean_coordinator.merge_branch("feature/hooks-db"),
        clean_coordinator.merge_branch("feature/animations"),
    ]
    for result in clean_results:
        print(f"  [{'OK' if result.success else 'CONFLICT'}] {result.branch}")

    def app_still_present(repo: Path) -> bool:
        return (repo / "app.py").exists() and (repo / "hooks_data.py").exists()

    if all(r.success for r in clean_results) and clean_coordinator.validate(app_still_present):
        clean_coordinator.promote_to("main")
        print("\nValidation passed -- promoted project/hookhub-merge-clean into main.")
        log = subprocess.run(
            ["git", "-C", str(repo_path), "log", "--oneline", "-5"],
            capture_output=True, text=True,
        )
        print("\nmain now contains:")
        print(log.stdout)
    else:
        print("\nValidation failed -- NOT promoting to main.")


if __name__ == "__main__":
    demo()
