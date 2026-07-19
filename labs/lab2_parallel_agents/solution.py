"""
Lab 2 - Parallel Agent Orchestrator (COMPLETE SOLUTION)

Fans out several simulated "agent" tasks with
concurrent.futures.ThreadPoolExecutor, where each task gets its own Git
Worktree, writes a file, and commits -- all without stepping on the others.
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
    name: str
    branch: str
    file_name: str
    file_content: str


@dataclass
class AgentResult:
    task_name: str
    branch: str
    worktree_path: Path
    commit_sha: str


def _run_git(worktree_path: Path, *args: str) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-C", str(worktree_path), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {worktree_path}: {result.stderr}")
    return result


def run_agent(task: AgentTask, manager: WorktreeManager, scratch_dir: Path) -> AgentResult:
    worktree = manager.create_worktree(task.branch, scratch_dir / task.name)

    (worktree.path / task.file_name).write_text(task.file_content)

    _run_git(worktree.path, "add", task.file_name)
    _run_git(worktree.path, "commit", "-m", f"{task.name}: add {task.file_name}")

    sha = _run_git(worktree.path, "rev-parse", "--short", "HEAD").stdout.strip()

    return AgentResult(
        task_name=task.name,
        branch=task.branch,
        worktree_path=worktree.path,
        commit_sha=sha,
    )


def orchestrate(
    tasks: list[AgentTask],
    manager: WorktreeManager,
    scratch_dir: Path,
    max_workers: int = 3,
) -> list[AgentResult]:
    results: list[AgentResult] = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {
            executor.submit(run_agent, task, manager, scratch_dir): task
            for task in tasks
        }

        for future in as_completed(future_to_task):
            task = future_to_task[future]
            try:
                results.append(future.result())
            except Exception as exc:
                raise RuntimeError(f"Agent '{task.name}' failed: {exc}") from exc

    return results


def demo() -> None:
    repo_path = create_sandbox_repo()
    scratch = new_scratch_dir()
    manager = WorktreeManager(repo_path)

    tasks = [
        AgentTask(
            name="animations-agent",
            branch="feature/animations",
            file_name="animations.py",
            file_content="def fade_in_up():\n    return {'animation': 'fadeInUp', 'duration_ms': 300}\n",
        ),
        AgentTask(
            name="hooks-db-agent",
            branch="feature/hooks-db",
            file_name="hooks_data.py",
            file_content="HOOKS = [\n    {'name': 'awesome-claude-code', 'stars': 17400},\n]\n",
        ),
        AgentTask(
            name="hero-redesign-agent",
            branch="feature/hero-redesign",
            file_name="hero.py",
            file_content="def render_hero():\n    return '<section class=\"hero anthropic-style\">Supercharge Claude Code</section>'\n",
        ),
    ]

    print(f"Sandbox repo: {repo_path}")
    print(f"Running {len(tasks)} agents in parallel...\n")

    results = orchestrate(tasks, manager, scratch)

    print("Agent results (order reflects completion time, not submission order):")
    for result in results:
        print(f"  [{result.task_name}] branch={result.branch} commit={result.commit_sha} -> {result.worktree_path}")

    print("\nAll worktrees after the parallel run:")
    for wt in manager.list_worktrees():
        print(f"  branch={wt.branch:<24} head={wt.head:<10} path={wt.path}")


if __name__ == "__main__":
    demo()
