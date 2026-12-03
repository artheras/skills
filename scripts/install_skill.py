#!/usr/bin/env python3
"""Install one or all verified skills into Claude Code, Codex, Cursor, or Aria Code."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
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


def install_one(repository: Path, skill_name: str, dest_root: Path) -> Path:
    """Copy a single skill folder into dest_root/<skill_name>, excluding caches."""
    skill_src = repository / "skills" / skill_name
    if not (skill_src / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill '{skill_name}' not found in the catalog.")
    dest_root.mkdir(parents=True, exist_ok=True)
    dest_path = dest_root / skill_name
    if dest_path.exists():
        shutil.rmtree(dest_path)
    shutil.copytree(
        skill_src,
        dest_path,
        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".DS_Store", "*.pyc"),
    )
    return dest_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_name", nargs="?", help="Name of the skill to install")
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
        for name in names:
            installed = install_one(repository, name, dest_root)
            if not args.all:
                print(f"Successfully installed '{name}' to {installed}")
        if args.all:
            print(f"Successfully installed {len(names)} skills to {dest_root}")
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
