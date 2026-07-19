# Lab Series: Orchestrating Parallel Agents with Git Worktrees

**Source material:** *Chapter 10 — Using Claude Code Desktop* (from the
book's PDF). That chapter is a walkthrough of a GUI product (Claude Code
Desktop): selecting a repo, switching between "Local worktree" and cloud
modes, running several coding agents at once, and merging their work back
together. There's no API to call directly — the chapter's real technical
payload is the **engineering pattern underneath the UI**:

1. **Git Worktrees** let you check out several branches of the same repo
   into separate directories simultaneously, without re-cloning.
2. **Parallel task orchestration** — multiple agents (local or "cloud")
   each work in their own isolated worktree/branch at the same time.
3. **Merge coordination** — independently developed branches get combined
   into one integration branch, conflicts get detected and handled
   explicitly, and the result is tested before being promoted to `main`.

This is a **3-lab series** in Python, one lab per pattern, each building on
the last. Together they take you from "what is a worktree" to "safely
merge three concurrently-developed features," which is exactly the arc
the chapter walks through in Figures 10.6 through 10.34.

| Lab | Chapter section it maps to | Concept |
|---|---|---|
| [Lab 1](#lab-1-git-worktree-manager) | *How Git worktrees enable parallel development* (p.282), *Understanding Git Worktrees in Claude Code* (p.295) | Wrap `git worktree add / list / remove` in Python |
| [Lab 2](#lab-2-parallel-agent-orchestrator) | *Orchestrating parallel local and cloud agents* (p.283), *Executing concurrent feature development* (p.286) | Run several isolated "agents" concurrently with `ThreadPoolExecutor` |
| [Lab 3](#lab-3-merge-coordinator) | *Merging parallel feature branches* (p.296), *Performing the merge* (p.305), *Testing before pushing* (p.307) | Merge branches into an integration branch, detect conflicts, gate on validation |

**Estimated time per lab: 15–30 minutes. Total series: ~60–90 minutes.**

## Prerequisites

- Python 3.13+ (this project already targets 3.13 via `.python-version`)
- `git` installed and on your `PATH` (any recent version)
- No third-party packages — everything uses the standard library
  (`subprocess`, `concurrent.futures`, `dataclasses`, `pathlib`)

## Project layout

```
lab-generator/
├── README.md                          <- you are here
└── labs/
    ├── common/
    │   └── sandbox.py                 <- creates a throwaway git repo for every lab to use
    ├── lab1_worktree_manager/
    │   ├── starter.py                 <- fill this in
    │   └── solution.py                <- reference implementation
    ├── lab2_parallel_agents/
    │   ├── starter.py
    │   └── solution.py
    └── lab3_merge_coordinator/
        ├── starter.py
        └── solution.py
```

Every lab is runnable on its own:

```bash
# from the lab-generator/ directory
python3 -m labs.lab1_worktree_manager.starter    # once you've filled it in
python3 -m labs.lab1_worktree_manager.solution   # reference run
```

Each lab creates its own **temporary** sandbox git repo under your system's
temp directory (via `tempfile.mkdtemp`) — nothing you run ever touches a
real project, and there's nothing to clean up in this repository itself.

---

## Lab 1: Git Worktree Manager

### 1. Lab Objectives & Constraints

- Programmatically create an isolated Git worktree tied to a new feature
  branch — the same operation Claude Code Desktop performs when you pick
  "Local worktree" mode.
- List all active worktrees for a repo and identify which branch and
  commit each one is checked out to.
- Safely remove a worktree once its work has been merged or discarded,
  leaving the branch's commit history untouched.

**Estimated Time: 15–30 minutes.**

### 2. Lab Instructions & Architecture

A Git worktree is a second (third, fourth...) working directory backed by
the *same* `.git` database. One repository, several checkouts, no
duplicated history:

```
~/scratch/
│
├── hookhub/                    <-- main worktree (branch: main)
│   ├── .git/                   <-- the ONE real git database lives here
│   ├── app.py
│   └── README.md
│
├── vigilant-feistel/           <-- worktree (branch: feature/animations)
│   ├── .git   ---------------->    (a file, not a dir — points back into hookhub/.git)
│   └── app.py
│
└── zealous-jemison/            <-- worktree (branch: feature/hooks-db)
    ├── .git   ---------------->    (points back into hookhub/.git)
    └── app.py
```

**Steps:**

1. Open `labs/lab1_worktree_manager/starter.py`.
2. Implement `WorktreeManager._run_git()` — a thin wrapper around
   `subprocess.run(["git", *args], cwd=self.repo_path, capture_output=True, text=True)`.
   Do **not** pass `check=True`; callers need to inspect `returncode` themselves.
3. Implement `create_worktree()` using:
   ```
   git worktree add -b <branch> <worktree_dir>
   ```
   then read the new worktree's HEAD with
   `git -C <worktree_dir> rev-parse --short HEAD`.
4. Implement `list_worktrees()` by parsing the output of:
   ```
   git worktree list --porcelain
   ```
   Blocks are separated by blank lines; each line is `<key> <value>`.
   Strip the `refs/heads/` prefix from the `branch` line.
5. Implement `remove_worktree()` using `git worktree remove <dir>`
   (append `--force` when requested).
6. Implement `demo()`: create two worktrees, print `list_worktrees()`,
   remove one, print the list again to confirm cleanup.

Function/class stubs to fill in (full hints are in the file itself):

```python
class WorktreeManager:
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)

    def _run_git(self, *args: str) -> subprocess.CompletedProcess:
        raise NotImplementedError

    def create_worktree(self, branch: str, worktree_dir: Path) -> Worktree:
        raise NotImplementedError

    def list_worktrees(self) -> list[Worktree]:
        raise NotImplementedError

    def remove_worktree(self, worktree_dir: Path, force: bool = False) -> None:
        raise NotImplementedError
```

Run it with:

```bash
python3 -m labs.lab1_worktree_manager.starter
```

### 3. Complete Solution

`labs/lab1_worktree_manager/solution.py`:

```python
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
```

**Sample output:**

```
All active worktrees:
  branch=main                 head=7b410ac    path=/tmp/labgen_.../hookhub
  branch=feature/animations   head=7b410ac    path=/tmp/labgen_.../vigilant-feistel
  branch=feature/hooks-db     head=7b410ac    path=/tmp/labgen_.../zealous-jemison

Remaining worktrees:
  branch=main                 head=7b410ac    path=/tmp/labgen_.../hookhub
  branch=feature/animations   head=7b410ac    path=/tmp/labgen_.../vigilant-feistel
```

---

## Lab 2: Parallel Agent Orchestrator

### 1. Lab Objectives & Constraints

- Use `concurrent.futures.ThreadPoolExecutor` to run multiple simulated
  coding-agent tasks in parallel, each on its own Git worktree/branch.
- Have each simulated agent perform an isolated file-writing task and
  commit it to its own branch, with **no shared mutable state** between
  concurrently running agents.
- Collect and report results as they complete — not in submission order —
  reflecting how independent agents finish at different times, exactly
  like the chapter's three simultaneous local/cloud sessions (p.287–294).

**Estimated Time: 15–30 minutes.**

### 2. Lab Instructions & Architecture

```
                        +---------------------------+
   tasks: [T1,T2,T3] -->|  ThreadPoolExecutor(3)     |
                        +-------------+---------------+
                                      |
              +------------------------+------------------------+
              |                        |                         |
          worker 1                 worker 2                  worker 3
     create_worktree()        create_worktree()         create_worktree()
     write file                write file                 write file
     git add && commit         git add && commit          git add && commit
              |                        |                         |
     branch: animations       branch: hooks-db          branch: hero-redesign
   (local session,           (local session,            (cloud background
    like p.286)               like p.291)                 agent, like p.287)
```

**Steps:**

1. Open `labs/lab2_parallel_agents/starter.py`. It imports the
   `WorktreeManager` you just built in Lab 1's `solution.py` — the
   orchestrator doesn't reinvent worktree handling, it composes it.
2. Implement `run_agent(task, manager, scratch_dir)`:
   - Create a worktree for `task.branch`.
   - Write `task.file_content` to `worktree_path / task.file_name`.
   - `git add` + `git commit` inside that worktree directory
     (`git -C <worktree_path> ...`).
   - Return an `AgentResult` with the resulting commit sha.
3. Implement `orchestrate(tasks, manager, scratch_dir, max_workers)`:
   - Submit `run_agent(...)` for every task via `executor.submit(...)`.
   - Collect results with `as_completed(...)`, **not** in the order you
     submitted them.
   - Wrap each `future.result()` call so one agent's failure is reported
     with which task caused it, rather than an opaque traceback.
4. Implement `demo()`: three `AgentTask`s (animations, hooks-db,
   hero-redesign), each touching a different file so nothing conflicts.

Stubs to fill in:

```python
def run_agent(task: AgentTask, manager: WorktreeManager, scratch_dir: Path) -> AgentResult:
    raise NotImplementedError

def orchestrate(
    tasks: list[AgentTask],
    manager: WorktreeManager,
    scratch_dir: Path,
    max_workers: int = 3,
) -> list[AgentResult]:
    raise NotImplementedError
```

Run it with:

```bash
python3 -m labs.lab2_parallel_agents.starter
```

### 3. Complete Solution

`labs/lab2_parallel_agents/solution.py`:

```python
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
```

**Sample output:**

```
Agent results (order reflects completion time, not submission order):
  [hooks-db-agent] branch=feature/hooks-db commit=ab2b913 -> ...
  [animations-agent] branch=feature/animations commit=3a9bb17 -> ...
  [hero-redesign-agent] branch=feature/hero-redesign commit=9feb3d9 -> ...

All worktrees after the parallel run:
  branch=main                     head=d1a0d16    path=.../hookhub
  branch=feature/animations       head=3a9bb17    path=.../animations-agent
  branch=feature/hero-redesign    head=9feb3d9    path=.../hero-redesign-agent
  branch=feature/hooks-db         head=ab2b913    path=.../hooks-db-agent
```

---

## Lab 3: Merge Coordinator

### 1. Lab Objectives & Constraints

- Create a temporary integration branch and merge multiple feature
  branches into it one at a time — mirroring the chapter's
  `project/hookhub-merge` branch (p.304–307).
- **Detect and report** merge conflicts (parsed from `git status
  --porcelain`) instead of blindly forcing a resolution, aborting cleanly
  with `git merge --abort` so the repo is left usable for the next step.
- Implement a validation gate: only promote the integration branch into
  the target branch (e.g. `main`) after every merge succeeded **and** a
  caller-supplied check passes — mirroring "Testing before pushing to
  project/hookhub" (p.307–309).

**Estimated Time: 15–30 minutes.**

### 2. Lab Instructions & Architecture

```
main ----o--------------------------------------------------> (untouched until promote)
          \
           \___ project/hookhub-merge   (temporary integration branch)
                     |
                     |-- merge feature/hooks-db        OK
                     |-- merge feature/animations      OK
                     |-- merge feature/hero-redesign   CONFLICT (app.py)
                     |                                   -> git merge --abort, report conflict
                     v
              validate(check_fn)  <-- simulated test gate
                     |
                     v (only if ALL merges succeeded AND validate() is True)
              promote_to("main")
```

**Steps:**

1. Open `labs/lab3_merge_coordinator/starter.py`. It reuses Lab 1's
   `WorktreeManager` to set up feature branches.
2. Implement `_run_git()` (same pattern as Lab 1).
3. Implement `create_integration_branch(base_branch, integration_name)`
   using `git checkout -b <integration_name> <base_branch>`.
4. Implement `merge_branch(branch)`:
   - Run `git merge --no-ff -m "Merge <branch>" <branch>`.
   - On success, return `MergeResult(branch, True)`.
   - On failure, run `git status --porcelain`, and collect every line
     whose two-letter status code is one of `UU, AA, DD, AU, UA, DU, UD`
     — those are unresolved conflicts. Strip the code+space prefix to get
     the filename.
   - Run `git merge --abort` to leave the repo clean, then return
     `MergeResult(branch, False, conflicted_files=[...])`.
5. Implement `validate(check_fn)` — just call `check_fn(self.repo_path)`
   and return its result. This stands in for "start the dev server and
   compare it to the original" from the chapter.
6. Implement `promote_to(target_branch)`: check out `target_branch`, then
   merge the integration branch into it.
7. Implement `demo()`: build three feature branches where **two of them
   edit the same line of the same file differently** (guaranteed
   conflict) and one touches an unrelated new file (clean merge). Merge
   all three into an integration branch, print which succeeded and
   which conflicted, and only call `validate()` + `promote_to()` if
   everything merged cleanly.

Stubs to fill in:

```python
def create_integration_branch(self, base_branch: str, integration_name: str) -> None:
    raise NotImplementedError

def merge_branch(self, branch: str) -> MergeResult:
    raise NotImplementedError

def validate(self, check_fn: Callable[[Path], bool]) -> bool:
    raise NotImplementedError

def promote_to(self, target_branch: str) -> None:
    raise NotImplementedError
```

Run it with:

```bash
python3 -m labs.lab3_merge_coordinator.starter
```

### 3. Complete Solution

`labs/lab3_merge_coordinator/solution.py`:

```python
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
```

**Sample output:**

```
Merge results:
  [OK] feature/hooks-db
  [OK] feature/animations
  [CONFLICT] feature/hero-redesign  conflicted files: ['app.py']

One or more branches conflict with the integration branch.
Per the chapter's workflow, this is where a human (or an agent,
under supervision) resolves the conflict by hand before testing
and promotion continue -- we do NOT auto-resolve it here.

--- Retrying with only the non-conflicting branches ---

  [OK] feature/hooks-db
  [OK] feature/animations

Validation passed -- promoted project/hookhub-merge-clean into main.

main now contains:
0c6217d Merge project/hookhub-merge-clean into main
b00377d initial project setup
78a2e51 Merge feature/animations
39ae6bb Merge feature/hooks-db
00fd64e feature: add animations
```

---

## When NOT to parallelize (from the chapter, p.316–317)

The chapter closes with a checklist worth internalizing before reaching
for `ThreadPoolExecutor` on real work:

- **Tightly coupled features** — if two tasks touch the same files or one
  depends on the other's output, run them sequentially instead.
- **Shared state / ordering constraints** — two agents editing the same
  config, schema, or route file will collide (this is exactly what Lab 3
  simulates on purpose).
- **Small tasks** — the overhead of spinning up an isolated
  worktree/agent/review cycle can exceed the time saved for a two-minute
  change.
- **High coordination cost** — if you're writing detailed specs just to
  keep agents from stepping on each other, you're losing the benefit of
  parallelism.
- **Exploratory or uncertain work** — parallel agents multiply
  uncertainty when you don't yet know the right approach; one focused,
  iterative session beats several parallel dead ends.

**Parallel Development Checklist:**

1. Ensure each task operates on independent files/components.
2. Verify the correct starting branch in each agent's prompt (or, in
   Python terms, each `AgentTask`/`MergeCoordinator` call).
3. Test the merged result before pushing to the target branch.
4. Clean up worktree directories after merging (`remove_worktree()`
   from Lab 1).
