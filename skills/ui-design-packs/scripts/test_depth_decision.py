import json
from pathlib import Path
import subprocess
import sys

import pytest

ENTRY = Path(__file__).with_name("design_packs.py")
ASSETS = ENTRY.parent.parent / "assets" / "depth-study"


def packet(which):
    return json.loads((ASSETS / f"{which}.example.json").read_text())


def raw(doc):
    return subprocess.run([sys.executable, str(ENTRY), "depth-for-project"],
                          input=json.dumps(doc).encode(), capture_output=True)


def choose(doc):
    result = raw(doc)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_same_skill_distinguishes_two_project_goals_and_styles():
    portfolio, product = packet("portfolio"), packet("product")
    product["directions"] += portfolio["directions"]
    p, q = choose(portfolio), choose(product)
    assert p["mode"] == "layered-2-5d" and q["mode"] == "interactive-3d"
    assert [r["value"] for r in p["rules"]] == ["#000000"]
    assert [r["value"] for r in q["rules"]] == ["#ffffff"]
    assert q["load_enhancement_after_content"]
    assert not any(q[x] for x in ("implementation_authorized", "model_bytes_independently_verified",
                                  "fallback_content_independently_verified"))


@pytest.mark.parametrize("delta,reason", [
    ({"capabilities": []}, "target-renderer-unavailable"),
    ({"surface": "ios"}, "target-renderer-unavailable"),
    ({"surface": "html-report"}, "target-renderer-unavailable"),
    ({"task": "read-evidence"}, "read-and-check-numbers-without-depth"),
    ({"depth_approved": False}, "current-project-did-not-select-depth"),
    ({"reduced_motion": True}, "respect-motion-preference"),
    ({"needs_spatial_interaction": False}, "fixed-views-answer-the-question"),
    ({"budget_bytes": None}, "model-byte-budget-not-demonstrated"),
    ({"budget_bytes": 95000}, "model-exceeds-project-budget"),
    ({"model": None}, "no-rights-reviewed-model-for-this-project"),
    ({"fallback_views": ["front"]}, "essential-static-views-missing"),
])
def test_depth_never_overrides_user_needs_limits_or_fallback(delta, reason):
    result = choose({**packet("product"), **delta})
    assert result["mode"] == "flat-or-static" and reason in result["reasons"]
    assert not result["load_enhancement_after_content"]
    if reason == "essential-static-views-missing":
        assert result["missing_fallback_views"] == ["rear"] and not result["fallback"]["complete_as_reported"]


def test_native_only_uses_reported_native_renderer_for_spatial_inspection():
    doc = {**packet("product"), "surface": "ios", "capabilities": ["native-model"]}
    doc["model"]["format"] = "usdz"
    assert choose(doc)["mode"] == "interactive-3d"
    doc.update(surface="web", capabilities=["webgl"])
    assert "web-model-format-not-supported" in choose(doc)["reasons"]


def test_scope_mismatch_or_unreviewed_rights_cannot_enable_3d():
    doc = packet("product")
    doc["model"]["project"] = "another-project"
    assert choose(doc)["mode"] == "flat-or-static"
    doc["model"].update(project="study-cabinet", rights_reviewed=False)
    assert choose(doc)["mode"] == "flat-or-static"


def test_project_rejects_depth_or_has_conflicting_style():
    doc = packet("portfolio")
    doc["directions"].append({"project": doc["project"], "origin": "user",
                              "trait": "effect", "value": "3d", "rule": "avoid"})
    assert choose(doc)["mode"] == "flat-or-static"
    doc["directions"].append({**doc["directions"][0], "value": "#ffffff"})
    assert choose(doc)["mode"] == "hold-for-style-clarification"


@pytest.mark.parametrize("delta", [{"required_views": []}, {"budget_bytes": True},
                                  {"depth_approved": "yes"}, {"fallback_views": ["rear", "rear"]}])
def test_malformed_briefs_are_rejected_without_approval(delta):
    result = raw({**packet("product"), **delta})
    assert result.returncode == 2 and not result.stdout
