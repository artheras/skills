import json
from pathlib import Path
import subprocess
import sys


def test_material_study_is_local_editable_and_discloses_the_camera_change():
    entry = Path(__file__).with_name("design_packs.py")
    study = json.loads(subprocess.check_output([sys.executable, str(entry), "material-study"]))
    assert study["license"] == "Apache-2.0"
    assert [s["id"] for s in study["stages"]] == [
        "blockout", "structure-and-contact", "walnut-finish", "rear-detail"]
    assert [s["camera"] for s in study["stages"]] == ["same-front-camera"] * 3 + ["different-rear-camera"]
    assert not study["custom_generation"] and not study["implementation_authorized"]
    assert Path(study["assets"]["editable_source"]).suffix == ".mjs"
    preview = Path(study["assets"]["preview_html"]).read_text()
    for stage in study["stages"]:
        img = Path(stage["image"])
        assert img.name in preview
        assert img.read_bytes()[8:12] == b"WEBP"
    assert "width=\"960\" height=\"680\"" in preview
