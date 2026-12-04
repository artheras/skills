"""Bundle the canonical catalog without maintaining a second source tree."""

from pathlib import Path
import shutil

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildCatalog(build_py):
    def run(self):
        super().run()
        root = Path(__file__).resolve().parent
        target = Path(self.build_lib) / "aria_skills" / "catalog"
        # Clean stale files when rebuilding after a skill/resource was removed.
        if target.exists():
            shutil.rmtree(target)
        for name in ("skills", ".claude-plugin"):
            shutil.copytree(
                root / name,
                target / name,
                ignore=shutil.ignore_patterns(
                    "__pycache__", ".pytest_cache", "*.pyc", ".DS_Store"
                ),
            )
        (target / "scripts").mkdir()
        for name in ("install_skill.py", "build_skill_lock.py"):
            shutil.copy2(root / "scripts" / name, target / "scripts" / name)


setup(cmdclass={"build_py": BuildCatalog})
