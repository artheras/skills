import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).with_name("design_packs.py")
ROOT = SCRIPT.parents[3]


def run(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True
    )


class References(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.targets = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.targets.extend(v for k, v in attrs if k in {"href", "src"})


def test_gallery_and_all_resources_work_offline(tmp_path):
    result = run("list", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    catalog = json.loads(result.stdout)
    assert catalog["schema_version"] == "aria.ui-design-packs.v1"
    assert len(catalog["packs"]) == 3
    gallery = Path(catalog["gallery"])
    assert set(References(gallery).targets) == {
        p["id"] + "/index.html" for p in catalog["packs"]
    }
    for item in catalog["packs"]:
        selected = run("resolve", item["id"], "--target", item["target"], cwd=tmp_path)
        assert selected.returncode == 0, selected.stderr
        pack = json.loads(selected.stdout)["pack"]
        assert {key: pack[key] for key in item} == item
        assert pack["license"] == "Apache-2.0"
        preview = Path(pack["assets"]["preview_html"])
        assert Path(pack["assets"]["stylesheet"]) == preview.with_name("pack.css")
        assert (preview.parent / "../compare.js").resolve() == Path(
            pack["assets"]["preview_controls"]
        )
        for link in References(preview).targets:
            assert link.startswith("#") or (preview.parent / link).resolve().is_file()
        if pack["id"] == "research-workbench":
            assert Path(pack["assets"]["component"]) == preview.with_name("review-panel.js")
            assert Path(pack["assets"]["integration_guide"]).is_file()
            assert Path(pack["assets"]["art_direction"]).is_file()
            assert [direction["id"] for direction in pack["directions"]] == ["terminal", "brief"]
            assert set(pack["states"]) == {
                "ready", "loading", "empty", "error", "forbidden", "approval-required"
            }
        else:
            assert "component" not in pack["assets"]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("pack,target", [
    ("../research-workbench", "web"),
    ("missing", "web"),
    ("editorial-report", "web"),
    ("product-launch", "swiftui"),
])
def test_invalid_selection_is_not_silently_coerced(pack, target):
    result = run("resolve", pack, "--target", target)
    assert result.returncode == 2
    assert result.stdout == ""


def test_filter_reports_only():
    result = run("list", "--target", "html-report")
    assert result.returncode == 0
    assert [p["id"] for p in json.loads(result.stdout)["packs"]] == ["editorial-report"]


def test_catalog_host_resolves_verified_assets():
    result = subprocess.run(
        [sys.executable, "-m", "aria_skills", "--root", str(ROOT), "run",
         "ui-design-packs", "design_packs.py", "--", "--demo"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert len(json.loads(result.stdout)["resolved"]) == 3
