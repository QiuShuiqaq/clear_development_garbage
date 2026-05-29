---
name: clear-development-garbage
description: Preview and remove local development garbage created during recent work, especially oversized temp artifacts and disposable build or test outputs. Use when the user asks to clear garbage, clean recent development junk, delete temporary artifacts, or remove temp/build outputs without touching source files or dependencies.
---

# Clear Development Garbage

Use this skill to clean disposable artifacts created during development while keeping the deletion scope tight and reviewable.

Start with a preview. Delete only after summarizing what will be removed and confirming the scope matches the user's request.

## Workflow

1. Preview candidates first by running:

```powershell
python scripts\clear_development_garbage.py --workspace <repo-or-workspace>
```

2. By default, this only scans `%LOCALAPPDATA%\Temp` for direct children matching `qiuai-*`.

3. If the user also wants disposable project outputs removed, include common workspace artifacts:

```powershell
python scripts\clear_development_garbage.py --workspace <repo-or-workspace> --include-common-build
```

4. After previewing, execute the same command with `--apply`.

5. Re-check freed space or remaining candidates and report the outcome clearly.

## Safe Scope

- Safe by default:
  - `%LOCALAPPDATA%\Temp\qiuai-*`
- Optional workspace cleanup with `--include-common-build`:
  - `dist`
  - `build`
  - `coverage`
  - `playwright-report`
  - `test-results`
  - `.next`
  - `.nuxt`
  - `.parcel-cache`
  - `.pytest_cache`
  - `.ruff_cache`
  - `.mypy_cache`
  - `.turbo`
  - `npm-debug.log`
  - `pnpm-debug.log`
  - `yarn-error.log`

Never delete:
- source files
- `.git`
- `node_modules`
- virtual environments
- anything outside `%LOCALAPPDATA%\Temp` or the explicit workspace path

If the user asks to delete anything broader than the safe scope, pause and confirm before continuing.

### scripts/
Use `scripts/clear_development_garbage.py` for both preview and deletion. Prefer this script over ad-hoc shell deletes so the cleanup rules stay consistent.
