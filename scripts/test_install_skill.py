from __future__ import annotations

from pathlib import Path

import pytest

import install_skill


def test_resolve_destination_targets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("ARIA_SKILLS_PATH", raising=False)
    assert install_skill.resolve_destination(str(tmp_path / "custom"), "claude") == tmp_path / "custom"
    assert install_skill.resolve_destination(None, "claude") == Path.home() / ".claude" / "skills"
    assert install_skill.resolve_destination(None, "codex") == Path.home() / ".codex" / "skills"
    assert install_skill.resolve_destination(None, "cursor") == Path.home() / ".cursor" / "skills"

    with pytest.raises(ValueError, match="ARIA_SKILLS_PATH"):
        install_skill.resolve_destination(None, "aria")

    monkeypatch.setenv("ARIA_SKILLS_PATH", str(tmp_path / "aria"))
    assert install_skill.resolve_destination(None, "aria") == tmp_path / "aria"


def test_install_single_and_all_skills(tmp_path: Path) -> None:
    dest_single = tmp_path / "single"
    assert install_skill.main(["point-in-time-research", "--dest", str(dest_single)]) == 0
    assert (dest_single / "point-in-time-research" / "SKILL.md").is_file()
    assert not list((dest_single / "point-in-time-research").rglob("__pycache__"))

    dest_all = tmp_path / "all"
    assert install_skill.main(["--all", "--dest", str(dest_all)]) == 0
    installed = {p.name for p in dest_all.iterdir() if p.is_dir()}
    assert "point-in-time-research" in installed
    assert "ui-design-system" in installed
    assert len(installed) == len(install_skill.list_skills(Path(__file__).resolve().parents[1]))


def test_install_missing_skill_fails_closed(tmp_path: Path) -> None:
    assert install_skill.main(["does-not-exist", "--dest", str(tmp_path)]) == 1
