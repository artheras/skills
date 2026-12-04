"""Portable catalog discovery and explicit local helper execution."""

import argparse
import json
import subprocess
import sys

from . import Catalog


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        help="Explicit skills repository root; otherwise use the bundled catalog",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "doctor", help="Verify catalog content hashes; no provider/model calls"
    )
    commands.add_parser(
        "list", help="List skills, bundled helpers and declared capabilities"
    )
    install = commands.add_parser(
        "install",
        help="Install skills in a local agent using the existing verified installer",
    )
    install.add_argument("skill", nargs="?")
    install.add_argument("--all", action="store_true")
    install.add_argument("--target", choices=["claude", "codex", "cursor", "aria"])
    install.add_argument("--dest")
    install.add_argument("--force", action="store_true")
    install.add_argument("--dry-run", action="store_true")
    show = commands.add_parser("show", help="Read a verified skill instruction file")
    show.add_argument("skill")
    run = commands.add_parser(
        "run",
        help="Explicitly execute a verified bundled helper under host permissions",
    )
    run.add_argument("--cwd", help="Working directory for input/output arguments")
    run.add_argument("--timeout", type=float, default=120)
    run.add_argument("skill")
    run.add_argument("script")
    run.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args(argv)
    try:
        catalog = Catalog(options.root)
        if options.command == "doctor":
            print(json.dumps(catalog.verify(), ensure_ascii=False))
        elif options.command == "list":
            print(
                json.dumps(
                    [
                        {
                            "name": item.name,
                            "description": item.description,
                            "plugin": item.plugin,
                            "version": item.version,
                            "scripts": item.scripts(),
                            "policy": item.policy(),
                        }
                        for item in catalog.list()
                    ],
                    ensure_ascii=False,
                )
            )
        elif options.command == "install":
            catalog.verify()
            args = [options.skill] if options.skill else []
            args.extend(
                flag
                for flag in ("--all", "--force", "--dry-run")
                if getattr(options, flag[2:].replace("-", "_"))
            )
            for flag in ("target", "dest"):
                if getattr(options, flag):
                    args.extend(["--" + flag, getattr(options, flag)])
            return subprocess.run(
                [
                    sys.executable,
                    str(catalog.root / "scripts" / "install_skill.py"),
                    *args,
                ],
                check=False,
            ).returncode
        elif options.command == "show":
            print(catalog.get(options.skill).instructions(), end="")
        else:
            args = options.args[1:] if options.args[:1] == ["--"] else options.args
            result = catalog.get(options.skill).run(
                options.script,
                args,
                approved=True,
                cwd=options.cwd,
                timeout=options.timeout,
            )
            sys.stdout.write(result.stdout)
            sys.stderr.write(result.stderr)
            return (
                result.returncode if result.returncode >= 0 else 128 - result.returncode
            )
        return 0
    except subprocess.TimeoutExpired:
        print("Skill script timed out; output may be incomplete", file=sys.stderr)
        return 124
    except (ValueError, OSError, KeyError, PermissionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
