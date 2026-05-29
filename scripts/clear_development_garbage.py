#!/usr/bin/env python3
import argparse
import fnmatch
import os
import shutil
from dataclasses import dataclass
from pathlib import Path


COMMON_BUILD_DIRS = {
    "build",
    "coverage",
    "dist",
    "playwright-report",
    "test-results",
    ".next",
    ".nuxt",
    ".parcel-cache",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".turbo",
}

COMMON_LOG_FILES = {
    "npm-debug.log",
    "pnpm-debug.log",
    "yarn-error.log",
}

SKIP_WALK_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
}


@dataclass
class Candidate:
    path: Path
    category: str
    size_bytes: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Preview or remove development garbage safely."
    )
    parser.add_argument(
        "--workspace",
        default=os.getcwd(),
        help="Workspace root for optional project artifact cleanup. Defaults to cwd.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Delete matched items. Without this flag, only preview candidates.",
    )
    parser.add_argument(
        "--include-common-build",
        action="store_true",
        help="Also include common build/test/cache artifacts inside the workspace.",
    )
    parser.add_argument(
        "--temp-pattern",
        action="append",
        default=["qiuai-*"],
        help="Glob pattern to match items directly under %%LOCALAPPDATA%%\\Temp.",
    )
    return parser.parse_args()


def is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def safe_size(path: Path) -> int:
    if not path.exists() and not path.is_symlink():
        return 0
    if path.is_file() or path.is_symlink():
        try:
            return path.stat().st_size
        except OSError:
            return 0

    total = 0
    for root, dirs, files in os.walk(path, topdown=True):
        dirs[:] = [d for d in dirs if not Path(root, d).is_symlink()]
        for name in files:
            file_path = Path(root, name)
            try:
                if not file_path.is_symlink():
                    total += file_path.stat().st_size
            except OSError:
                continue
    return total


def find_temp_candidates(temp_dir: Path, patterns: list[str]) -> list[Candidate]:
    if not temp_dir.exists():
        return []

    candidates: list[Candidate] = []
    for item in temp_dir.iterdir():
        if any(fnmatch.fnmatch(item.name, pattern) for pattern in patterns):
            candidates.append(
                Candidate(
                    path=item,
                    category="temp",
                    size_bytes=safe_size(item),
                )
            )
    return candidates


def find_workspace_candidates(workspace: Path) -> list[Candidate]:
    if not workspace.exists():
        return []

    candidates: list[Candidate] = []
    for root, dirs, files in os.walk(workspace, topdown=True):
        current = Path(root)

        pruned_dirs: list[str] = []
        for dirname in dirs:
            if dirname in SKIP_WALK_DIRS:
                continue

            dir_path = current / dirname
            if dirname in COMMON_BUILD_DIRS:
                candidates.append(
                    Candidate(
                        path=dir_path,
                        category="workspace-build",
                        size_bytes=safe_size(dir_path),
                    )
                )
                continue

            pruned_dirs.append(dirname)

        dirs[:] = pruned_dirs

        for filename in files:
            if filename in COMMON_LOG_FILES:
                file_path = current / filename
                candidates.append(
                    Candidate(
                        path=file_path,
                        category="workspace-log",
                        size_bytes=safe_size(file_path),
                    )
                )
    return candidates


def ensure_safe_target(candidate: Candidate, temp_dir: Path, workspace: Path) -> None:
    resolved = candidate.path.resolve()
    if candidate.category == "temp":
        if resolved.parent != temp_dir.resolve():
            raise RuntimeError(f"Refusing to delete temp target outside temp root: {resolved}")
        return

    if candidate.category.startswith("workspace"):
        if not is_within(resolved, workspace):
            raise RuntimeError(f"Refusing to delete workspace target outside workspace: {resolved}")
        if candidate.path.name not in COMMON_BUILD_DIRS and candidate.path.name not in COMMON_LOG_FILES:
            raise RuntimeError(f"Refusing to delete unexpected workspace target: {resolved}")
        return

    raise RuntimeError(f"Unknown cleanup category for target: {resolved}")


def remove_candidate(candidate: Candidate) -> None:
    if candidate.path.is_dir() and not candidate.path.is_symlink():
        shutil.rmtree(candidate.path, ignore_errors=False)
    else:
        candidate.path.unlink(missing_ok=True)


def format_gb(size_bytes: int) -> str:
    return f"{size_bytes / (1024 ** 3):.2f} GB"


def main() -> int:
    args = parse_args()

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise RuntimeError("LOCALAPPDATA is not set.")

    temp_dir = Path(local_app_data) / "Temp"
    workspace = Path(args.workspace).resolve()

    candidates = find_temp_candidates(temp_dir, args.temp_pattern)
    if args.include_common_build:
        candidates.extend(find_workspace_candidates(workspace))

    unique_candidates: dict[Path, Candidate] = {}
    for candidate in candidates:
        unique_candidates[candidate.path.resolve()] = candidate
    ordered = sorted(
        unique_candidates.values(),
        key=lambda candidate: candidate.size_bytes,
        reverse=True,
    )

    if not ordered:
        print("No cleanup candidates found.")
        return 0

    total_size = sum(candidate.size_bytes for candidate in ordered)
    print("Cleanup candidates:")
    for candidate in ordered:
        print(f"- [{candidate.category}] {candidate.path} ({format_gb(candidate.size_bytes)})")
    print(f"Total candidates: {len(ordered)}")
    print(f"Total size: {format_gb(total_size)}")

    if not args.apply:
        print("Preview only. Re-run with --apply to delete these items.")
        return 0

    removed = 0
    failed: list[str] = []
    for candidate in ordered:
        try:
            ensure_safe_target(candidate, temp_dir, workspace)
            remove_candidate(candidate)
            removed += candidate.size_bytes
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{candidate.path}: {exc}")

    print(f"Removed size estimate: {format_gb(removed)}")
    if failed:
        print("Failed targets:")
        for entry in failed:
            print(f"- {entry}")
        return 1

    print("Cleanup completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
