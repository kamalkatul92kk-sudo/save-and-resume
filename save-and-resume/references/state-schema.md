# Checkpoint schema (`save-and-resume/1`)

You give `save` a JSON object. The script adds the fields marked *auto*. Text fields are limited to 4,000 characters and lists to 200 items: summarise, and point to a file for detail.

| Field | Type | Required | Notes |
|---|---|---|---|
| `goal` | string | yes | Outcome and success test |
| `status` | `in_progress` (default), `blocked`, `waiting_on_human`, `done` | no | `done` needs `done[]` filled in |
| `constraints` | list of `{text, source, quote?}` | no | `source` is `user`, `system`, `file` or `agent`. Put the user's exact words in `quote` |
| `approvals` | list of `{text, by, at?, scope?}` | no | Resume shows these with a "re-confirm" note. They never authorise irreversible steps on their own |
| `done` | list of strings | no | Include proof: file name, count, test result |
| `decisions` | list of `{decision, why?}` | no | |
| `next_steps` | list of strings | yes, unless `status` is `done` or `blockers` is set | First item must be runnable now |
| `open_questions` | list of strings | no | |
| `blockers` | list of strings | no | |
| `facts_to_reverify` | list of `{claim, how_to_check?}` | no | For anything outside files and git |
| `notes` | list of strings | no | Anything else; keep short |
| `artifacts` | list of `{path, role?}` | no | Relative paths resolve from the folder you save in. Files get a SHA-256; folders get a per-file SHA-256 (up to 500 files; `.git`, `node_modules`, `__pycache__`, `.venv` and the state folder are skipped) |
| `task` | string | no | Or pass `--task` |
| `schema`, `seq`, `saved_at`, `journal_position`, `saved_by`, `environment` | | *auto* | `environment` has the working folder and, in a git repo, branch, commit and number of uncommitted files |

## Commands

| Command | What it does | Exit codes |
|---|---|---|
| `save --task T [--file F \| --json S \| stdin] [--carry] [--redact] [--agent NAME]` | Validate, scan for secrets, snapshot artifacts, write `checkpoints/NNNN-<time>.json` (never overwrites) and refresh `RESUME.md` | 0 saved, 2 bad input, 3 possible secret |
| `log --task T KIND TEXT...` | Append a line to `journal.jsonl`. KIND is `done`, `decision`, `next`, `blocker`, `question`, `constraint`, `note`. For `decision`, write `what :: why` | 0, 2, 3 |
| `resume --task T [--cwd DIR] [--json]` | Print the brief for the newest readable checkpoint, the drift report and any journal lines written after it | 0, 2 |
| `verify --task T [--cwd DIR]` | Drift report only | 0 nothing changed, 1 drift or unsaved journal lines, 2 no state |
| `list --task T` | One line per checkpoint | 0, 2 |
| `tasks` | Tasks that have saved state | 0 |

Global option `--dir DIR` (before or after the command) or env `SAVE_AND_RESUME_DIR` sets where state lives. Default `./.save-and-resume`.

## `--carry`

`save --carry` starts from the newest checkpoint, adds your `log` lines written since then (`done`, `decision`, `next`, `blocker`, `question`, `constraint`, `note` go to the matching list), then replaces any top-level field you pass. Passing `next_steps` replaces the whole list. Use it for routine saves so you only write what changed.

A save without `--carry` is a full replacement: you are saying the JSON you gave is complete, and earlier journal lines count as folded in.

## Where files go

```
.save-and-resume/
  .gitignore                 contains "*"
  <task>/
    checkpoints/0001-20261207T201500Z.json, 0002-...json
    journal.jsonl            one JSON line per `log`
    RESUME.md                readable copy of the newest checkpoint
```

Task names are lower-cased and reduced to letters, digits, dot, dash and underscore (max 64 characters), so `../x` can't point outside the state folder. Files are created with owner-only permissions.

## What the drift report can and can't see

- Sees: file content changed, file missing, file newly present, folder files added, removed or modified, git branch, commit and uncommitted count, saved folder different from current folder.
- Doesn't see: web pages, databases, remote services, other people's decisions, anything you didn't list under `artifacts` or `facts_to_reverify`.
- Edge cases: files over 200 MB are tracked by existence and size only; folders over 500 files by file count only; symlinks inside folders are skipped.
