#!/usr/bin/env python3
"""Link this repository to the shared sandbox development environment."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional


def _legacy_vscode_task_link(source: Path, destination: Path) -> Optional[Path]:
    if source.name != ".vscode" or destination.name != ".vscode":
        return None
    if not destination.is_dir() or destination.is_symlink():
        return None

    entries = list(destination.iterdir())
    if len(entries) != 1 or entries[0].name != "tasks.json":
        return None

    legacy_link = entries[0]
    legacy_source = source / "tasks.json"
    if legacy_link.is_symlink() and legacy_link.resolve() == legacy_source.resolve():
        return legacy_link
    return None


def _validate_link(source: Path, destination: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(f"Sandbox asset does not exist: {source}")

    if destination.is_symlink():
        if destination.resolve() == source.resolve():
            return
        raise FileExistsError(f"Refusing to replace existing symlink: {destination}")

    if destination.exists():
        if (
            source.is_dir()
            and destination.is_dir()
            and (
                not any(destination.iterdir())
                or _legacy_vscode_task_link(source, destination) is not None
            )
        ):
            return
        raise FileExistsError(f"Refusing to replace existing path: {destination}")

    if destination.parent.exists() and not destination.parent.is_dir():
        raise NotADirectoryError(
            f"Cannot create {destination}: {destination.parent} is not a directory"
        )


def _ensure_link(source: Path, destination: Path, project_root: Path) -> None:
    if destination.is_symlink() and destination.resolve() == source.resolve():
        print(f"Already linked: {destination.relative_to(project_root)}")
        return

    if destination.exists():
        legacy_link = _legacy_vscode_task_link(source, destination)
        if legacy_link is not None:
            legacy_link.unlink()
        destination.rmdir()

    destination.parent.mkdir(parents=True, exist_ok=True)
    relative_source = os.path.relpath(source, destination.parent)
    destination.symlink_to(relative_source, target_is_directory=source.is_dir())
    print(f"Linked: {destination.relative_to(project_root)} -> {relative_source}")


def main() -> int:
    sandbox_root = Path(__file__).resolve().parent
    project_root = sandbox_root.parent
    links = (
        (sandbox_root / ".devcontainer", project_root / ".devcontainer"),
        (sandbox_root / ".vscode", project_root / ".vscode"),
        (sandbox_root / "scripts", project_root / "scripts"),
    )

    try:
        for source, destination in links:
            _validate_link(source, destination)
        for source, destination in links:
            _ensure_link(source, destination, project_root)
    except OSError as error:
        print(f"init_sandbox.py: {error}", file=sys.stderr)
        if os.name == "nt":
            print(
                "On Windows, enable Developer Mode or grant permission to create "
                "symbolic links.",
                file=sys.stderr,
            )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
