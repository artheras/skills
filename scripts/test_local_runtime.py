"""The catalog is usable by local clients and importing projects without a service."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from aria_skills import Catalog, IntegrityError
from aria_skills.__main__ import main
from build_skill_lock import build_lock

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def catalog(tmp_path):
    root = tmp_path / "portable-catalog"
    (root / "skills").mkdir(parents=True)
    (root / ".claude-plugin").mkdir()
    for name in ("profit-engine", "terminal-software-design"):
        shutil.copytree(ROOT / "skills" / name, root / "skills" / name)
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "metadata": {"version": "test"},
                "plugins": [
                    {
                        "name": "test",
                        "skills": [
                            "./skills/profit-engine",
                            "./skills/terminal-software-design",
                        ],
                    }
                ],
            }
        )
    )
    (root / ".claude-plugin" / "skills.lock.json").write_text(
        json.dumps(build_lock(root))
    )
    return Catalog(root)


def test_catalog_and_current_lock_agree_without_cloud_environment(monkeypatch):
    monkeypatch.delenv("ARIA_SKILLS_ROOT", raising=False)
    assert Catalog().verify()["verified_skills"] == 38
    assert Catalog().verify()["cloud_required"] is False
    assert "profit-engine" in {item.name for item in Catalog().list()}


def test_programmatic_real_profit_calculation_preserves_data_contract(
    catalog, tmp_path
):
    skill = catalog.get("profit-engine")
    period = {
        key: 0
        for key in (
            "cogs",
            "platform_commission",
            "advertising",
            "logistics",
            "warehousing",
            "returns",
            "refunds",
            "payment_fees",
            "penalties",
            "fx_impact",
            "tax",
        )
    }
    period.update(revenue=100, cogs=40)
    data = tmp_path / "orders.json"
    data.write_text(
        json.dumps(
            {
                "stores": [
                    {
                        "name": "local",
                        "currency": "USD",
                        "current": period,
                        "prior": {**period, "revenue": 90},
                    }
                ]
            }
        )
    )
    result = skill.run("profit_waterfall.py", [data.name], approved=True, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["portfolio"]["total_current_profit"] == 60
    assert report["portfolio"]["total_prior_profit"] == 50
    assert report["stores"][0]["bridge"]["profit_change"] == 10


def test_host_must_explicitly_approve_execution(catalog):
    with pytest.raises(PermissionError, match="approval"):
        catalog.get("profit-engine").run("profit_waterfall.py", ["--demo"])
    with pytest.raises(PermissionError, match="declare"):
        catalog.get("terminal-software-design").run("anything.py", approved=True)


@pytest.mark.parametrize(
    "name",
    [
        "../profit_waterfall.py",
        "/tmp/arbitrary.py",
        "test_profit_waterfall.py",
        "missing.py",
    ],
)
def test_only_named_bundled_helpers_are_executable(catalog, name):
    with pytest.raises(ValueError, match="bundled"):
        catalog.get("profit-engine").run(name, approved=True)


def test_failed_helper_stays_a_failure(catalog, tmp_path):
    (tmp_path / "invalid.json").write_text("not JSON")
    result = catalog.get("profit-engine").run(
        "profit_waterfall.py", ["invalid.json"], approved=True, cwd=tmp_path
    )
    assert result.returncode == 1 and "Invalid input:" in result.stderr
    assert not result.stdout


def test_tampered_script_or_policy_cannot_run_even_after_skill_was_loaded(catalog):
    skill = catalog.get("profit-engine")
    (skill.path / "scripts" / "profit_waterfall.py").write_text(
        'raise RuntimeError("changed")'
    )
    with pytest.raises(IntegrityError):
        skill.run("profit_waterfall.py", ["--demo"], approved=True)


def test_lock_path_traversal_is_rejected(catalog):
    lockfile = catalog.root / ".claude-plugin" / "skills.lock.json"
    lock = json.loads(lockfile.read_text())
    next(iter(lock["skills"].values()))["path"] = "../outside"
    lockfile.write_text(json.dumps(lock))
    with pytest.raises(IntegrityError, match="path"):
        Catalog(catalog.root)


def test_symlink_resource_is_rejected(catalog, tmp_path):
    skill = catalog.get("profit-engine")
    script = skill.path / "scripts" / "profit_waterfall.py"
    other = tmp_path / "other.py"
    other.write_bytes(script.read_bytes())
    script.unlink()
    script.symlink_to(other)
    with pytest.raises(IntegrityError, match="symlink"):
        skill.instructions()


def test_environment_selects_explicit_catalog(monkeypatch, catalog):
    monkeypatch.setenv("ARIA_SKILLS_ROOT", str(catalog.root))
    assert len(Catalog().list()) == 2
    assert Catalog(ROOT).verify()["verified_skills"] == 38


def test_cli_preserves_script_arguments_and_exit_status(catalog, tmp_path, capsys):
    (tmp_path / "bad.json").write_text("{}")
    assert (
        main(
            [
                "--root",
                str(catalog.root),
                "run",
                "--cwd",
                str(tmp_path),
                "profit-engine",
                "profit_waterfall.py",
                "--",
                "missing.json",
            ]
        )
        == 1
    )
    assert "Invalid input:" in capsys.readouterr().err
    assert main(["--root", str(catalog.root), "doctor"]) == 0
    assert json.loads(capsys.readouterr().out)["verified_skills"] == 2


def test_cli_install_reuses_existing_installer_and_preserves_existing_files(tmp_path):
    dest = tmp_path / "agent-skills"
    command = [
        sys.executable,
        "-m",
        "aria_skills",
        "--root",
        str(ROOT),
        "install",
        "profit-engine",
        "--dest",
        str(dest),
    ]
    first = subprocess.run(command, capture_output=True, text=True, cwd=ROOT)
    assert first.returncode == 0, first.stderr
    assert (dest / "profit-engine" / "SKILL.md").is_file()
    note = dest / "profit-engine" / "my-notes.txt"
    note.write_text("keep me")
    second = subprocess.run(command, capture_output=True, text=True, cwd=ROOT)
    assert second.returncode != 0 and note.read_text() == "keep me"


def test_timeout_does_not_report_success(catalog, monkeypatch):
    def expired(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", expired)
    assert (
        main(
            [
                "--root",
                str(catalog.root),
                "run",
                "--timeout",
                "0.001",
                "profit-engine",
                "profit_waterfall.py",
                "--demo",
            ]
        )
        == 124
    )


@pytest.mark.parametrize(
    "description,expected",
    [
        (
            ">-\n  Explain profit\n  from complete costs.",
            "Explain profit from complete costs.",
        ),
        ("|-\n  First line\n  Second line", "First line\nSecond line"),
        ('"A local helper"', "A local helper"),
    ],
)
def test_discovery_metadata_handles_catalog_frontmatter(catalog, description, expected):
    path = catalog.root / "skills" / "profit-engine" / "SKILL.md"
    path.write_text(
        "---\nname: profit-engine\ndescription: " + description + "\n---\nBody"
    )
    lock = catalog.root / ".claude-plugin" / "skills.lock.json"
    lock.write_text(json.dumps(build_lock(catalog.root)))
    assert Catalog(catalog.root).get("profit-engine").description == expected
