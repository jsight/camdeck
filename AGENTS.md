# Python / uv

This is a **Python project**. Use **`uv`** for all package and environment work — never call
`pip`, `pip-tools`, `poetry`, or a bare `python -m venv` directly.

- Install/sync dependencies: `uv sync`
- Add a dependency: `uv add <package>` (`uv add --dev <package>` for dev-only)
- Remove a dependency: `uv remove <package>`
- Run a command in the project env: `uv run <command>` (e.g. `uv run pytest`, `uv run python script.py`)
- Run a one-off tool without adding it as a dependency: `uv run --with <package> <command>` or `uvx <tool>`
- Update the lockfile: `uv lock`

Don't hand-edit `pyproject.toml` dependency lists or `uv.lock` — let `uv` manage them.

# GuardRails (gur)

This project uses **GuardRails** (`gur`), a task-and-quality-gate tracker for AI agents.
It is initialized in `.guardrails/` (SQLite-backed, already run via `gur init`).

**Use the MCP tools, not the `gur` CLI.** The `gur` MCP server is installed globally for
Claude Code and exposes `task_*`, `gate_*`, `dependency_add`, and `search` as native tools —
prefer calling those directly over shelling out to `gur ...` via Bash. Only fall back to the
CLI (documented below) if the MCP tools are unavailable in the current session, and treat
that as worth mentioning to the user since it means the MCP server isn't connected.

## Core model

- **Tasks**: units of work. Types: `task`, `bug`, `feature`, `epic`. Priorities: 0=critical
  … 4=lowest. Statuses: `open`, `in_progress`, `closed`.
- **Gates**: quality requirements (test, review, approval, manual, deploy, qa, security, doc,
  or any custom type) linked to a task. **A task cannot be closed until every gate linked to
  it has passed.** Gates are reusable definitions; each task needs its own pass/fail record
  (a pass on one task does not carry over to another).
- **Dependencies**: `blocker` tasks must close before `blocked` tasks can close. `gur ready`
  / `task_ready` shows only unblocked work.

## Workflow (use the MCP tool names below, not `gur` shell commands)

1. **Before starting nontrivial work**, create a task: `task_create` (title, type, priority).
2. Mark it in progress: `task_update` with `status: in_progress`.
3. If the work needs verification before it can be considered done, create and link a gate:
   `gate_create` (type: test/review/approval/manual/deploy/qa/security/doc), then `gate_link`
   to attach it to the task.
4. Do the work.
5. Verify each linked gate and record the result: `gate_pass` (or `gate_fail` if it doesn't
   pass — fix the issue and re-verify).
6. Close the task: `task_close` with a `reason`. This fails if any linked gate hasn't passed.
7. Use `task_ready` to find unblocked work, `task_list` / `search` to look things up, `task_show`
   for full detail.

## Rules for agents

- **Prefer the MCP tools over the `gur` CLI in every case above.** Only drop to Bash + `gur`
  if the MCP tools aren't showing up in your tool list.
- Don't close a task that has open/failed gates linked to it — fix and re-verify instead of
  forcing it closed.
- Prefer real verification (running tests, checking output) before marking a gate `pass`.
  Don't rubber-stamp gates.
- Use `dependency_add` to express ordering between tasks instead of just writing it in a
  description.
- When in doubt about whether something warrants a task, err on the side of creating one for
  anything more than a trivial one-line fix — it gives the user visibility and an audit trail.

## MCP tools (server name: `gur`)

`task_list`, `task_show`, `task_create`, `task_update`, `task_close`, `task_ready`,
`gate_list`, `gate_show`, `gate_create`, `gate_link`, `gate_pass`, `gate_fail`,
`dependency_add`, `search`.

## CLI reference (fallback only)

Run `gur --help`, `gur gate --help`, or `gur <command> --help` for full flag details.
Add `--json` to any command for machine-readable output.
