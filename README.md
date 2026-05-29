# clear-development-garbage

A Codex skill for safely previewing and removing development garbage created during recent work.

It is designed to help with cases like oversized temp artifacts, disposable build outputs, and test leftovers without touching source files, dependencies, or git metadata.

## What It Cleans

By default, the skill previews direct children of `%LOCALAPPDATA%\Temp` that match:

- `qiuai-*`

Optionally, it can also scan a workspace for common disposable artifacts such as:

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

## Safety Rules

The cleanup flow is intentionally conservative.

It does not delete:

- source files
- `.git`
- `node_modules`
- virtual environments
- anything outside `%LOCALAPPDATA%\Temp` or the explicit workspace path

The script supports preview mode first, then deletion with `--apply`.

## Repository Layout

```text
.
|-- README.md
|-- SKILL.md
|-- agents/
|   `-- openai.yaml
`-- scripts/
    `-- clear_development_garbage.py
```

## Install

Copy this repository into your Codex skills directory and keep the folder name as `clear-development-garbage`.

Typical Windows location:

```powershell
C:\Users\<you>\.codex\skills\clear-development-garbage
```

## Usage In Codex

Ask Codex things like:

- `clear garbage`
- `clean recent development junk`
- `delete temporary artifacts`
- `remove temp/build outputs`

The skill is designed to preview first, summarize the scope, and only then apply deletion.

## Manual Usage

Preview temp cleanup:

```powershell
python scripts\clear_development_garbage.py --workspace D:\Workspace
```

Preview temp cleanup plus common workspace build artifacts:

```powershell
python scripts\clear_development_garbage.py --workspace D:\Workspace --include-common-build
```

Apply deletion:

```powershell
python scripts\clear_development_garbage.py --workspace D:\Workspace --apply
```

Apply deletion including common workspace build artifacts:

```powershell
python scripts\clear_development_garbage.py --workspace D:\Workspace --include-common-build --apply
```

## Notes

The default temp matching pattern is currently tuned for the `qiuai-*` artifact family discovered during local cleanup. You can extend the script later if your projects generate other predictable temporary directory names.
