import json
from pathlib import Path
import subprocess
import sys

import pytest

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ENTRY = ASSETS.parent / "scripts" / "design_packs.py"


def rule(project, trait, value, decision="require"):
    return {"project": project, "origin": "user", "trait": trait, "value": value, "rule": decision}


def lookup(project, surface, jobs, *, capabilities=(), directions=(), exclude=()):
    return subprocess.run([sys.executable, str(ENTRY), "materials-for-project"],
                          input=json.dumps({"project": project, "surface": surface, "jobs": list(jobs),
                                            "directions": list(directions), "capabilities": list(capabilities),
                                            "exclude_resources": list(exclude)}).encode(),
                          capture_output=True)


def okay(*args, **kwargs):
    process = lookup(*args, **kwargs)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def test_same_library_routes_different_projects_without_style_leak():
    private_rules = [rule("portfolio", "background", "#000000"),
                     rule("portfolio", "aesthetic", "terminal", "avoid")]
    portfolio = okay("portfolio", "web", ["show-project-proof"], directions=private_rules)
    warehouse = okay("inventory", "web", ["find-and-open-results", "review-before-submit"],
                     directions=[*private_rules, rule("inventory", "background", "#ffffff")],
                     capabilities=["interactive-web"])
    assert [x["id"] for x in portfolio["materials"]] == ["change-evidence"]
    assert [x["id"] for x in warehouse["materials"]] == ["browse-detail", "decision-review"]
    assert [x["value"] for x in warehouse["rules"]] == ["#ffffff"]
    assert "terminal" not in json.dumps(warehouse)
    assert warehouse["reuse_existing_theme"] and not warehouse["implementation_authorized"]


@pytest.mark.parametrize("surface", ["ios", "desktop-native"])
def test_native_only_gets_behavior_reference_not_web_code(surface):
    packet = okay("mobile-project", surface, ["save-a-form"], capabilities=["interactive-web"])
    row = packet["materials"][0]
    assert row["mode"] == "behavior-reference"
    assert list(row["assets"]) == ["integration_guide"]


def test_web_theme_reference_and_user_exclusion_are_distinct():
    result = okay("product", "web", ["explain-product", "show-project-proof"],
                  exclude=["change-evidence"], capabilities=["interactive-web"])
    assert list(result["materials"][0]["assets"]) == ["preview_html"]
    assert result["materials"][0]["mode"] == "layout-reference"
    assert result["alternatives"][0]["reason"] == "resource-excluded"


def test_motion_opt_in_and_stills_for_all_media_variants():
    args = ("assembly", "web", ["explain-object-assembly"])
    caps = ["image-assets", "interactive-web", "webgl", "video", "motion"]
    video = okay(*args, capabilities=caps)["materials"][0]
    assert set(video["assets"]) == {"mp4", "assembled_png", "expanded_png"}
    model = okay(*args, capabilities=[c for c in caps if c != "video"])["materials"][0]
    assert set(model["assets"]) == {"animated_glb", "assembled_png", "expanded_png"}
    still = okay(*args, capabilities=caps, directions=[rule("assembly", "effect", "animation", "avoid")])
    assert still["materials"][0]["mode"] == "static-states"


def test_no_artificial_default_when_project_says_no_3d():
    result = okay("project", "web", ["show-an-object"], capabilities=["image-assets"],
                  directions=[rule("project", "effect", "3d", "avoid")])
    assert result["status"] == "no-bundled-match"
    assert result["alternatives"][0]["use"] == "plain-diagram-and-caption"


def test_report_uses_print_layout_not_app_widget_or_interactive_media():
    result = okay("report", "html-report", ["read-a-report", "track-progress"])
    assert result["materials"][0]["mode"] == "adapt-print-layout"
    assert result["alternatives"][0]["use"] == "print-friendly-text"


def test_no_match_copy_without_image_support():
    result = okay("search", "web", ["explain-empty-search"])
    assert not result["materials"] and result["alternatives"][0]["use"] == "clear-recovery-copy"


def test_conflicting_rules_block_shortlist_but_do_not_block_other_projects():
    result = okay("site", "web", ["show-project-proof"],
                  directions=[rule("site", "background", "#000000"), rule("site", "background", "#ffffff")])
    assert result["status"] == "clarify-project-style"
    assert not result["materials"]


def test_resolved_assets_are_bundled_and_licensed_for_every_supported_job():
    jobs = ["show-project-proof", "explain-product", "review-a-claim", "read-a-report",
            "find-and-open-results", "explain-empty-search", "review-before-submit",
            "track-progress", "save-a-form", "show-feedback", "show-an-object", "explain-object-assembly"]
    for i in range(0, len(jobs), 4):
        result = okay("fixture-project", "web", jobs[i:i + 4],
                      capabilities=["interactive-web", "image-assets", "motion", "webgl", "video"])
        assert len(result["materials"]) == 4 and not result["visual_artifact_independently_verified"]
        for row in result["materials"]:
            assert row["license"] == "Apache-2.0"
            assert all(Path(path).is_file() and Path(path).is_relative_to(ASSETS)
                       for path in row["assets"].values())


@pytest.mark.parametrize("jobs", [["unknown"], ["save-a-form"] * 2, ["track-progress"] * 5])
def test_unknown_duplicate_or_excessive_jobs_fail_instead_of_guessing(jobs):
    result = lookup("site", "web", jobs)
    assert result.returncode == 2 and not result.stdout
