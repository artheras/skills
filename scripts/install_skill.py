#!/usr/bin/env python3
"""Install one or all verified skills into Claude Code, Codex, Cursor, or Aria Code."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from build_skill_lock import build_lock

TARGET_PATHS = {
    "claude": Path.home() / ".claude" / "skills",
    "codex": Path.home() / ".codex" / "skills",
    "cursor": Path.home() / ".cursor" / "skills",
}


def resolve_destination(dest: str | None, target: str | None) -> Path:
    """Resolve the target skills directory from --dest, --target, or ARIA_SKILLS_PATH."""
    if dest:
        return Path(dest).expanduser()
    if target == "aria" or (target is None and os.environ.get("ARIA_SKILLS_PATH")):
        aria_path = os.environ.get("ARIA_SKILLS_PATH")
        if aria_path:
            return Path(aria_path).expanduser()
        if target == "aria":
            raise ValueError("ARIA_SKILLS_PATH is not set and --dest was not provided.")
    if target in TARGET_PATHS:
        if target == "codex" and os.environ.get("CODEX_HOME"):
            return Path(os.environ["CODEX_HOME"]).expanduser() / "skills"
        return TARGET_PATHS[target]
    raise ValueError(
        "Specify --target (claude|codex|cursor|aria), --dest, or set ARIA_SKILLS_PATH."
    )


def verify_catalog_lock(repository: Path) -> None:
    """Ensure the repository skills match .claude-plugin/skills.lock.json."""
    lock_path = repository / ".claude-plugin" / "skills.lock.json"
    if not lock_path.is_file():
        raise RuntimeError(f"Missing integrity lock: {lock_path}")
    expected = json.loads(lock_path.read_text(encoding="utf-8"))
    actual = build_lock(repository)
    if expected != actual:
        raise RuntimeError(
            "Catalog integrity check failed (.claude-plugin/skills.lock.json mismatch). "
            "Run `python scripts/build_skill_lock.py` or pass --skip-lock-check."
        )


def list_skills(repository: Path) -> list[str]:
    """Return sorted skill directory names under skills/ that contain SKILL.md."""
    skills_dir = repository / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        entry.name
        for entry in skills_dir.iterdir()
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    )


def check_destination(repository: Path, skill_name: str, dest_root: Path, *, force: bool = False) -> None:
    """Reject destructive overlaps and unrequested replacement before copying."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", skill_name):
        raise ValueError(f"Invalid skill name: {skill_name!r}")
    skill_src = repository / "skills" / skill_name
    if not (skill_src / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill '{skill_name}' not found in the catalog.")
    dest_path = dest_root / skill_name
    source, destination = skill_src.resolve(), dest_path.resolve()
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError(f"Source and destination overlap: {dest_path}")
    if dest_path.is_symlink():
        raise ValueError(f"Refusing to replace a symlink: {dest_path}")
    if dest_path.exists():
        if not dest_path.is_dir():
            raise ValueError(f"Destination is not a skill directory: {dest_path}")
        if not force:
            raise FileExistsError(f"Already installed: {dest_path}. Use --force to replace it with a backup.")


def install_one(repository: Path, skill_name: str, dest_root: Path, *, force: bool = False) -> Path:
    """Stage a complete copy, retain an old-install backup, and roll back failed promotion."""
    check_destination(repository, skill_name, dest_root, force=force)
    skill_src = repository / "skills" / skill_name
    dest_root.mkdir(parents=True, exist_ok=True)
    dest_path = dest_root / skill_name
    with tempfile.TemporaryDirectory(prefix=f".{skill_name}-", dir=dest_root) as staging:
        staged = Path(staging) / skill_name
        shutil.copytree(
            skill_src, staged,
            ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".DS_Store", "*.pyc"),
        )
        check_destination(repository, skill_name, dest_root, force=force)
        backup = None
        if dest_path.exists():
            backup_root = dest_root / ".backups"
            backup_root.mkdir(exist_ok=True)
            backup = backup_root / f"{skill_name}-{uuid.uuid4().hex}"
            dest_path.rename(backup)
        try:
            staged.rename(dest_path)
        except OSError:
            if backup is not None:
                backup.rename(dest_path)
            raise
    return dest_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_name", nargs="?", help="Name of the skill to install")
    parser.add_argument(
        "--force", action="store_true",
        help="Replace an existing skill, retaining its previous directory under .backups/",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Check the lock and destinations without copying",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Install every skill in the catalog",
    )
    parser.add_argument(
        "--target",
        choices=["claude", "codex", "cursor", "aria"],
        help="Client runtime target directory (claude, codex, cursor, or aria)",
    )
    parser.add_argument(
        "--dest",
        help="Explicit destination directory (overrides --target and ARIA_SKILLS_PATH)",
    )
    parser.add_argument(
        "--skip-lock-check",
        action="store_true",
        help="Skip verifying .claude-plugin/skills.lock.json before copying",
    )
    args = parser.parse_args(argv)

    if not args.all and not args.skill_name:
        parser.error("Provide a skill_name or pass --all.")
    if args.all and args.skill_name:
        parser.error("Cannot combine a specific skill_name with --all.")

    repository = Path(__file__).resolve().parents[1]
    try:
        dest_root = resolve_destination(args.dest, args.target)
        if not args.skip_lock_check:
            verify_catalog_lock(repository)
        names = list_skills(repository) if args.all else [args.skill_name]
        if not names:
            raise RuntimeError("No skills found in catalog.")
        # Check the whole batch before changing any installed skill.
        for name in names:
            check_destination(repository, name, dest_root, force=args.force)
        if args.dry_run:
            for name in names:
                print(f"Would install '{name}' to {dest_root / name}")
            return 0
        for name in names:
            installed = install_one(repository, name, dest_root, force=args.force)
            if not args.all:
                print(f"Successfully installed '{name}' to {installed}")
        if args.all:
            print(f"Successfully installed {len(names)} skills to {dest_root}")
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
