from __future__ import annotations

from pathlib import Path

import pytest

import install_skill


def test_resolve_destination_targets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("ARIA_SKILLS_PATH", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)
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


def test_codex_home_overrides_default(monkeypatch, tmp_path):
    monkeypatch.setenv('CODEX_HOME', str(tmp_path / 'custom-codex'))
    assert install_skill.resolve_destination(None, 'codex') == tmp_path / 'custom-codex' / 'skills'
    assert install_skill.resolve_destination(str(tmp_path / 'explicit'), 'codex') == tmp_path / 'explicit'


def test_existing_install_is_preserved_without_force(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    target = install_skill.install_one(repo, 'point-in-time-research', tmp_path)
    note = target / 'local-notes.md'
    note.write_text('custom instructions')
    with pytest.raises(FileExistsError):
        install_skill.install_one(repo, 'point-in-time-research', tmp_path)
    assert note.read_text() == 'custom instructions'


def test_force_preserves_backup_and_installs_new_tree(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    target = install_skill.install_one(repo, 'point-in-time-research', tmp_path)
    (target / 'local-notes.md').write_text('custom instructions')
    install_skill.install_one(repo, 'point-in-time-research', tmp_path, force=True)
    backups = list((tmp_path / '.backups').iterdir())
    assert len(backups) == 1
    assert (backups[0] / 'local-notes.md').read_text() == 'custom instructions'
    assert not (target / 'local-notes.md').exists()
    assert (target / 'SKILL.md').is_file()


def test_copy_failure_preserves_existing_install(monkeypatch, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    target = install_skill.install_one(repo, 'point-in-time-research', tmp_path)
    (target / 'local-notes.md').write_text('custom instructions')
    def fail(*args, **kwargs):
        raise OSError('disk full')
    monkeypatch.setattr(install_skill.shutil, 'copytree', fail)
    with pytest.raises(OSError, match='disk full'):
        install_skill.install_one(repo, 'point-in-time-research', tmp_path, force=True)
    assert (target / 'local-notes.md').read_text() == 'custom instructions'
    assert not list(tmp_path.glob('.point-in-time-research-*'))


def test_promotion_failure_restores_backup(monkeypatch, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    target = install_skill.install_one(repo, 'point-in-time-research', tmp_path)
    (target / 'local-notes.md').write_text('custom instructions')
    rename = Path.rename
    def fail_promotion(self, destination):
        if self.parent.name.startswith('.point-in-time-research-'):
            raise OSError('promotion failed')
        return rename(self, destination)
    monkeypatch.setattr(Path, 'rename', fail_promotion)
    with pytest.raises(OSError, match='promotion failed'):
        install_skill.install_one(repo, 'point-in-time-research', tmp_path, force=True)
    assert (target / 'local-notes.md').read_text() == 'custom instructions'


@pytest.mark.parametrize('name', ['../point-in-time-research', '/tmp/skill', '..'])
def test_path_traversal_is_rejected(name, tmp_path):
    with pytest.raises(ValueError, match='Invalid skill name'):
        install_skill.install_one(Path(__file__).resolve().parents[1], name, tmp_path)


def test_source_overlap_and_symlink_are_rejected(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    with pytest.raises(ValueError, match='overlap'):
        install_skill.install_one(repo, 'point-in-time-research', repo / 'skills', force=True)
    outside = tmp_path / 'outside'
    outside.mkdir()
    dest = tmp_path / 'dest'
    dest.mkdir()
    (dest / 'point-in-time-research').symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match='symlink'):
        install_skill.install_one(repo, 'point-in-time-research', dest, force=True)
    assert outside.is_dir()


def test_dry_run_does_not_write(tmp_path):
    dest = tmp_path / 'new-install'
    assert install_skill.main(['point-in-time-research', '--dest', str(dest), '--dry-run']) == 0
    assert not dest.exists()


def test_all_preflights_conflicts_before_installing(tmp_path):
    existing = tmp_path / 'ui-design-system'
    existing.mkdir()
    (existing / 'local-notes.md').write_text('keep')
    assert install_skill.main(['--all', '--dest', str(tmp_path)]) == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == ['ui-design-system']
