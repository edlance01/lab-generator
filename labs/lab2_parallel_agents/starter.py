"""
Lab 2 - Parallel Agent Orchestrator (STARTER)

The chapter runs three "coding agents" at once: a local session adding
animations, a local session updating a JSON database, and a cloud
background agent redesigning a hero section -- each isolated to its own
Git Worktree / branch (Figures 10.10-10.20). This lab reproduces that
pattern: fan out several simulated "agent" tasks with
concurrent.futures.ThreadPoolExecutor, where each task gets its own
worktree, writes a file, and commits -- all without stepping on the
others.

This builds directly on Lab 1's WorktreeManager. Fill in the
`raise NotImplementedError` sections below.
"""
from __future__ import annotations

import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from labs.common.sandbox import create_sandbox_repo, new_scratch_dir
from labs.lab1_worktree_manager.solution import WorktreeManager


@dataclass
class AgentTask:
    """One unit of work a simulated agent will carry out on its own branch."""
    name: str          # e.g. "animations-agent"
    branch: str         # e.g. "feature/animations"
    file_name: str      # e.g. "animations.py"
    file_content: str   # what to write into that file


@dataclass
class AgentResult:
    task_name: str
    branch: str
    worktree_path: Path
    commit_sha: str


def run_agent(task: AgentTask, manager: WorktreeManager, scratch_dir: Path) -> AgentResult:
    """
    Simulate a single coding agent completing one isolated feature:

    1. Create a worktree for task.branch under scratch_dir / task.name
       using manager.create_worktree(...).
    2. Write task.file_content to (worktree_path / task.file_name).
    3. Stage and commit inside that worktree:
         git -C <worktree_path> add <file_name>
         git -C <worktree_path> commit -m "<task.name>: add <file_name>"
       (Use subprocess.run directly with cwd=worktree_path, or
       subprocess.run(["git", "-C", str(worktree_path), ...]) -- either
       is fine. Raise RuntimeError on any non-zero exit code.)
    4. Get the resulting commit sha with
       `git -C <worktree_path> rev-parse --short HEAD`.
    5. Return an AgentResult.

    Note this function must be safe to call concurrently for DIFFERENT
    tasks -- each one only ever touches its own worktree directory, so
    there should be no shared mutable state between calls.
    """
    raise NotImplementedError


def orchestrate(
    tasks: list[AgentTask],
    manager: WorktreeManager,
    scratch_dir: Path,
    max_workers: int = 3,
) -> list[AgentResult]:
    """
    Run every task in `tasks` concurrently using ThreadPoolExecutor(max_workers=...).

    Steps:
    1. Open a ThreadPoolExecutor as a context manager.
    2. Submit run_agent(task, manager, scratch_dir) for every task, keeping
       a mapping of future -> task (a dict works well) so you can report
       which task failed if one does.
    3. Use as_completed(...) to collect results as they finish (NOT in
       submission order -- that's the point of running them in parallel).
    4. Return the list of AgentResult objects.

    Hint: git's index/lock files are per-worktree, but each worktree still
    shares the same underlying .git directory. If you see "fatal: Unable
    to create '.git/index.lock'" style errors, look at whether two agents
    are running `git` commands against the SAME worktree path at once --
    they shouldn't be, if each AgentTask has a distinct branch/name.
    """
    raise NotImplementedError


def demo() -> None:
    """
    1. Build a sandbox repo + WorktreeManager (like Lab 1).
    2. Define three AgentTask objects mirroring the chapter's example:
       - animations-agent -> branch "feature/animations",
         writes "animations.py"
       - hooks-db-agent    -> branch "feature/hooks-db",
         writes "hooks_data.py"
       - hero-redesign-agent -> branch "feature/hero-redesign",
         writes "hero.py"
    3. Call orchestrate(tasks, manager, scratch_dir).
    4. Print each AgentResult, and then manager.list_worktrees() to show
       all three branches now exist side by side.
    """
    raise NotImplementedError


if __name__ == "__main__":
    demo()
