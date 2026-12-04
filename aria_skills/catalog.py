"""Load verified skill resources without a server, cloud account or network call."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Sequence


class IntegrityError(ValueError):
    pass


def _hash(folder: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if (
            any(
                part in {"__pycache__", ".pytest_cache", ".DS_Store"}
                for part in relative.parts
            )
            or path.suffix == ".pyc"
        ):
            continue
        if path.is_symlink():
            raise IntegrityError(f"Skill resources cannot be symlinks: {relative}")
        if path.is_file():
            digest.update(relative.as_posix().encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


@dataclass(frozen=True)
class Skill:
    name: str
    plugin: str
    version: str
    path: Path
    sha256: str

    def verify(self) -> None:
        if self.path.is_symlink() or _hash(self.path) != self.sha256:
            raise IntegrityError(f"Integrity check failed for {self.name}")

    def instructions(self) -> str:
        self.verify()
        return (self.path / "SKILL.md").read_text(encoding="utf-8")

    @property
    def description(self) -> str:
        """Discovery metadata using the catalog/Aria loader's scalar conventions."""
        text = self.instructions()
        parts = text.split("---", 2)
        if len(parts) != 3 or parts[0].strip():
            raise IntegrityError("Skill frontmatter is missing")
        lines = parts[1].splitlines()
        for index, line in enumerate(lines):
            if not line.startswith("description:"):
                continue
            value = line[len("description:") :].strip()
            if value not in {">", ">-", "|", "|-"}:
                return value.strip("\"'")
            words = []
            for continuation in lines[index + 1 :]:
                if continuation and not continuation[0].isspace():
                    break
                if continuation.strip():
                    words.append(continuation.strip())
            return (" " if value.startswith(">") else "\n").join(words)
        raise IntegrityError("Skill description is missing")

    def policy(self) -> dict:
        self.verify()
        return json.loads((self.path / "skill-policy.json").read_text(encoding="utf-8"))

    def scripts(self) -> list[str]:
        self.verify()
        return sorted(
            path.name
            for path in (self.path / "scripts").glob("*.py")
            if not path.name.startswith(("test_", "__"))
        )

    def run(
        self,
        script: str,
        args: Sequence[str] = (),
        *,
        approved: bool = False,
        cwd: str | Path | None = None,
        timeout: float = 120,
        python: str | Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run a named bundled helper; preserve its exit status and output.

        The caller supplies user approval and enforces the returned policy with
        its own sandbox/tool permissions. This subprocess interface is not a sandbox.
        Relative input/output arguments are resolved against cwd (the caller's
        current directory by default), never against the installed package.
        """
        if approved is not True:
            raise PermissionError(
                "Host approval is required before executing a skill script"
            )
        policy = self.policy()
        if policy.get("scripts", {}).get("execution") != "approval":
            raise PermissionError(
                "This skill does not declare executable bundled scripts"
            )
        if not isinstance(script, str) or script not in self.scripts():
            raise ValueError("Select a bundled Python helper from skill.scripts()")
        if isinstance(args, (str, bytes)) or any(
            not isinstance(arg, str) or "\0" in arg for arg in args
        ):
            raise ValueError("Script arguments must be a sequence of strings")
        if (
            isinstance(timeout, bool)
            or not math.isfinite(float(timeout))
            or float(timeout) <= 0
        ):
            raise ValueError("Timeout must be a positive finite number")
        return subprocess.run(
            [str(python or sys.executable), str(self.path / "scripts" / script), *args],
            cwd=cwd,
            timeout=float(timeout),
            capture_output=True,
            text=True,
            check=False,
        )


class Catalog:
    def __init__(self, root: str | Path | None = None):
        # An explicit checkout is useful for pinned project integrations. Installed
        # wheels carry the same catalog and lock, with no private-repository dependency.
        selected = root if root is not None else os.environ.get("ARIA_SKILLS_ROOT")
        if selected is None:
            source = Path(__file__).resolve().parents[1]
            selected = (
                source
                if (source / ".claude-plugin" / "skills.lock.json").is_file()
                else Path(__file__).parent / "catalog"
            )
        self.root = Path(selected).expanduser().resolve()
        lock = json.loads(
            (self.root / ".claude-plugin" / "skills.lock.json").read_text(
                encoding="utf-8"
            )
        )
        if lock.get("schema_version") != "aria.skills-lock.v1":
            raise IntegrityError("Unsupported skill lock schema")
        self.version = str(lock["catalog_version"])
        self._skills = {}
        for key, entry in lock["skills"].items():
            plugin, name = key.split(":", 1)
            if (
                not re.fullmatch("[a-z0-9][a-z0-9-]{0,63}", name)
                or entry["path"] != "skills/" + name
            ):
                raise IntegrityError("Invalid skill lock path")
            path = self.root / "skills" / name
            if path.is_symlink() or self.root not in path.resolve().parents:
                raise IntegrityError("Skill path escapes catalog")
            if name in self._skills:
                raise IntegrityError("Skill names must be unique across plugins")
            self._skills[name] = Skill(
                name, plugin, entry["version"], path, entry["sha256"]
            )

    def get(self, name: str) -> Skill:
        skill = self._skills[name]
        skill.verify()
        return skill

    def list(self) -> list[Skill]:
        return [self.get(name) for name in sorted(self._skills)]

    def verify(self) -> dict:
        skills = self.list()
        return {
            "catalog_version": self.version,
            "verified_skills": len(skills),
            "integrity": "verified",
            "execution": "host-approval-required",
            "cloud_required": False,
        }
