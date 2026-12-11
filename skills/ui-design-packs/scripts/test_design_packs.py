import json
from html.parser import HTMLParser
from pathlib import Path
import struct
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
    } | {"reference-atlas/index.html", "task-progress/index.html", "change-evidence/index.html", "review-workspace/index.html", "browse-detail/index.html", "motion-feedback/index.html", "form-save/index.html", "material-objects/index.html", "relay-motion/index.html", "design-study/index.html", "website-flow/index.html", "experience-trial/index.html"}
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


@pytest.mark.parametrize("surface", ["workspace", "website", "workflow", "native"])
def test_reference_atlas_is_filterable_and_bundled(surface, tmp_path):
    result = run("references", "--surface", surface, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    atlas = json.loads(result.stdout)
    assert atlas["schema_version"] == "aria.design-reference-atlas.v1"
    (pattern,) = atlas["patterns"]
    assert pattern["surface"] == surface
    preview = Path(atlas["preview_html"])
    rendered = preview.read_text(encoding="utf-8")
    assert pattern["source"]["url"] in References(preview).targets
    assert f'id="{pattern["id"]}"' in rendered
    assert pattern["preview_fragment"] == f'#{pattern["id"]}'
    assert pattern["use_when"] and pattern["avoid_when"]
    assert len(pattern["apply"]) == len(pattern["verify"]) == 2
    assert list(tmp_path.iterdir()) == []


def test_reference_atlas_only_links_to_unbundled_sources():
    atlas = json.loads(run("references").stdout)
    preview = Path(atlas["preview_html"])
    parser = References(preview)
    observed = {url for url in parser.targets if url.startswith("https://")}
    assert observed == {p["source"]["url"] for p in atlas["patterns"]}
    assert len(observed) == 4
    assert all(url in {"atlas.css", "../index.html", "../decision-review/index.html"} or url.startswith("#")
               for url in parser.targets if url not in observed)


def test_reference_atlas_rejects_unknown_surfaces():
    result = run("references", "--surface", "unknown")
    assert result.returncode == 2 and not result.stdout


def test_workflow_reference_resolves_original_component(tmp_path):
    atlas = json.loads(run("references", "--surface", "workflow", cwd=tmp_path).stdout)
    (pattern,) = atlas["patterns"]
    implementation = pattern["implementation"]
    assert implementation["target"] == "web"
    assert implementation["license"] == "Apache-2.0"
    assets = {name: Path(path) for name, path in implementation["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    index = assets["preview_html"]
    assert set(References(index).targets) == {
        "review.css", "review.js", "preview.js",
        "../reference-atlas/index.html#review-before-commit",
    }
    assert all((index.parent / link.split("#")[0]).is_file()
               for link in References(index).targets)


def test_component_registry_has_self_contained_sources(tmp_path):
    result = run("components", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["schema_version"] == "aria.ui-components.v1"
    assert {c["id"] for c in data["components"]} == {"task-progress", "decision-review", "change-evidence", "browse-detail", "motion-feedback", "form-save", "material-objects", "relay-motion", "simulation-replay"}
    selected = json.loads(run("components", "--id", "task-progress", cwd=tmp_path).stdout)
    (component,) = selected["components"]
    assert component["dependencies"] == []
    assert component["variants"] == ["compact", "brief"]
    assert set(component["states"]) == {"queued", "running", "failed", "unverified", "verified", "unknown"}
    assets = {k: Path(v) for k, v in component["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    links = References(assets["preview_html"]).targets
    assert set(links) == {
        "../index.html", "../decision-review/index.html", "progress.css",
        "progress.js", "fixture.js", "preview.js",
    }
    assert all((assets["preview_html"].parent / path).is_file() for path in links)
    assert not list(tmp_path.iterdir())


def test_component_registry_rejects_unknown_ids():
    result = run("components", "--id", "../task-progress")
    assert result.returncode == 2 and not result.stdout


def test_change_evidence_assets_and_composed_preview(tmp_path):
    result = run("components", "--id", "change-evidence", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assert entry["dependencies"] == []
    assert entry["preview_dependencies"] == ["task-progress", "decision-review"]
    assert set(entry["states"]) == {"passed", "failed", "not_run", "unavailable"}
    preview = Path(entry["assets"]["preview_html"])
    targets = References(preview).targets
    assert len(targets) == 9
    assert all((preview.parent / path).is_file() for path in targets)


def test_review_workspace_and_type_declarations_are_bundled():
    data = json.loads(run("components").stdout)
    entries = {entry["id"]: entry for entry in data["components"]}
    declarations = {Path(entry["assets"]["type_declarations"]) for key, entry in entries.items() if key not in {"material-objects", "relay-motion"}}
    assert len(declarations) == 1
    (schema,) = declarations
    assert "AriaEvidenceModel" in schema.read_text(encoding="utf-8")
    workspace = Path(entries["change-evidence"]["assets"]["workspace_preview"])
    assert all((workspace.parent / target.split("#")[0]).is_file()
               for target in References(workspace).targets if not target.startswith("#"))


def test_browse_detail_registry_and_original_offline_art(tmp_path):
    result = run("components", "--id", "browse-detail", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assert entry["variants"] == ["project-board", "resource-library"]
    assert set(entry["states"]) == {"results", "detail", "first-use", "no-match"}
    assets = {k: Path(v) for k, v in entry["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    assert all((preview.parent / x.split("#")[0]).is_file()
               for x in References(preview).targets if not x.startswith("#"))
    first, no_match = (assets[k].read_text() for k in ("first_use_svg", "no_match_svg"))
    assert first != no_match
    for svg in (first, no_match):
        assert 'viewBox="0 0 168 108"' in svg
        assert "<script" not in svg and "href=" not in svg


def test_motion_feedback_catalog_and_assets(tmp_path):
    result = run("components", "--id", "motion-feedback", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assert entry["dependencies"] == []
    assert set(entry["states"]) == {"idle", "working", "complete", "failed"}
    assert entry["variants"] == ["workflow-feedback", "native-disclosure", "panel-entry"]
    assets = {k: Path(v) for k, v in entry["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    assert all((preview.parent / x.split("#")[0]).is_file()
               for x in References(preview).targets if not x.startswith("#"))
    assert "prefers-reduced-motion: reduce" in assets["stylesheet"].read_text()


def test_form_save_registry_uses_existing_feedback(tmp_path):
    result = run("components", "--id", "form-save", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assert entry["dependencies"] == ["motion-feedback"]
    assert set(entry["states"]) == {"idle", "invalid", "saving", "failed", "saved"}
    assets = {k: Path(v) for k, v in entry["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    links = References(preview).targets
    assert "../motion-feedback/feedback.js" in links
    assert all((preview.parent / x.split("#")[0]).is_file() for x in links if not x.startswith("#"))


def test_material_objects_have_portable_geometry_and_transparent_renders(tmp_path):
    result = run("components", "--id", "material-objects", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assert entry["dependencies"] == []
    assets = {k: Path(v) for k, v in entry["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    assert all((preview.parent / x.split("#")[0]).is_file()
               for x in References(preview).targets if not x.startswith("#"))
    models = []
    for finish in ("slate", "porcelain"):
        raw = assets[finish + "_glb"].read_bytes()
        assert len(raw) < 450_000
        assert struct.unpack_from("<4sII", raw) == (b"glTF", 2, len(raw))
        size, kind = struct.unpack_from("<I4s", raw, 12)
        assert kind == b"JSON"
        model = json.loads(raw[20:20 + size])
        assert model["asset"]["version"] == "2.0"
        assert "images" not in model and len(model["buffers"]) == 1
        assert all("uri" not in b for b in model["buffers"])
        assert len(model["meshes"]) >= 8
        assert any(m["name"].endswith(" edge") for m in model["materials"])
        models.append(model)
        for angle in ("studio", "profile"):
            png = assets[f"{finish}_{angle}_png"].read_bytes()
            assert len(png) < 320_000
            assert png[:16] == b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
            assert struct.unpack_from(">IIBB", png, 16) == (768, 768, 8, 6)
    assert models[0]["accessors"] == models[1]["accessors"]
    assert [n["name"] for n in models[0]["nodes"] if "mesh" in n] == [n["name"] for n in models[1]["nodes"] if "mesh" in n]
    assert models[0]["materials"] != models[1]["materials"]


def test_relay_motion_assets_and_editable_clip(tmp_path):
    result = run("components", "--id", "relay-motion", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    (entry,) = json.loads(result.stdout)["components"]
    assets = {k: Path(v) for k, v in entry["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    assert all((preview.parent / x.split("#")[0]).is_file()
               for x in References(preview).targets if not x.startswith("#"))
    assert assets["mp4"].read_bytes()[4:8] == b"ftyp"
    assert assets["preview_webm"].read_bytes()[:4] == b"\x1a\x45\xdf\xa3"
    for key in ("assembled_png", "expanded_png"):
        png = assets[key].read_bytes()
        assert struct.unpack_from(">IIBB", png, 16) == (720, 720, 8, 6)
    assert assets["assembled_png"].read_bytes() != assets["expanded_png"].read_bytes()
    raw = assets["animated_glb"].read_bytes()
    assert struct.unpack_from("<4sII", raw) == (b"glTF", 2, len(raw))
    size, kind = struct.unpack_from("<I4s", raw, 12)
    assert kind == b"JSON"
    model = json.loads(raw[20:20 + size])
    assert all("uri" not in b for b in model["buffers"])
    assert "images" not in model
    assert len(model["animations"]) == 1
    (clip,) = model["animations"]
    assert clip["name"] == "Relay_Open_Hold_Close"
    targets = {(model["nodes"][c["target"]["node"]]["name"], c["target"]["path"]) for c in clip["channels"]}
    assert targets == {("Relay_Cap", "translation"), ("Relay_Inner", "translation")}
    for sampler in clip["samplers"]:
        clock = model["accessors"][sampler["input"]]
        assert clock["min"] == [0] and clock["max"] == [3.75]
        assert clock["count"] == 91


def test_read_only_study_resolver_exposes_one_fixture_and_three_directions(tmp_path):
    brief = "复核 FY2026 毛利率"
    result = run("study", "--brief", brief, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["brief"] == brief and data["custom_generation"] is False
    assert data["dataset"] == "synthetic_fy2026_claims"
    assert [d["hierarchy"] for d in data["directions"]] == [
        "claims_first", "finding_first", "workbench_intro_finding_first",
    ]
    assets = {k: Path(v) for k, v in data["assets"].items()}
    assert all(path.is_file() for path in assets.values())
    preview = assets["preview_html"]
    links = References(preview).targets
    assert "../browse-detail/browse.js" in links and "fixture.js" in links
    assert all((preview.parent / x.split("#")[0]).is_file() for x in links if not x.startswith("#"))
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("brief", [" ", "x" * 501])
def test_study_rejects_empty_or_oversized_brief(brief):
    result = run("study", "--brief", brief)
    assert result.returncode == 2 and not result.stdout


@pytest.mark.parametrize("kind,action", [("personal","contact the person"), ("company","request a demo")])
def test_website_flow_resolves_concepts_without_authorization(kind, action, tmp_path):
    result = run("website-flow", "--kind", kind, "--brief", "A sample", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    flow = json.loads(result.stdout)
    assert flow["stage"] == "research" and flow["implementation_authorized"] is False
    assert action in flow["primary_actions_to_choose_from"]
    assert flow["preview_query"] == "?kind=" + kind
    files = {k: Path(v) for k, v in flow["assets"].items()}
    assert all(p.is_file() for p in files.values())
    assert all((files["preview_html"].parent / x.split("#")[0]).is_file()
               for x in References(files["preview_html"]).targets if not x.startswith("#"))
    assert not list(tmp_path.iterdir())


def review_packet(packet):
    return subprocess.run([sys.executable, str(SCRIPT), "website-review"],
                          input=json.dumps(packet), text=True, capture_output=True)


def example_packet():
    return json.loads((SCRIPT.parents[1] / "assets/website-flow/review-packet.example.json").read_text())


def test_review_id_changes_with_region_scope_or_artifact_and_does_not_authorize():
    packet = example_packet()
    result = review_packet(packet)
    assert result.returncode == 0, result.stderr
    saved = json.loads(result.stdout)
    assert saved["state"] == "awaiting_user_approval"
    assert saved["implementation_authorized"] is False and saved["artifacts_verified"] is False
    assert json.loads(review_packet(dict(reversed(list(packet.items())))).stdout) == saved
    for key, value in (("choice", "hero-b+proof-a"), ("scope", ["homepage", "contact"]), ("revision", 3)):
        assert json.loads(review_packet({**packet, key: value}).stdout)["review_id"] != saved["review_id"]
    packet["previews"]["mobile"]["sha256"] = "a" * 64
    assert json.loads(review_packet(packet).stdout)["review_id"] != saved["review_id"]


@pytest.mark.parametrize("case", ["forged_approval","missing_view","same_hash","wrong_width","oversized"])
def test_invalid_website_review_packets_are_rejected(case):
    packet = example_packet()
    if case == "forged_approval":
        packet["approved"] = True
    elif case == "missing_view":
        del packet["previews"]["mobile"]
    elif case == "same_hash":
        packet["previews"]["mobile"]["sha256"] = packet["previews"]["desktop"]["sha256"]
    elif case == "wrong_width":
        packet["previews"]["mobile"]["width"] = 1440
    else:
        packet["brief"] = "x" * 40000
    result = review_packet(packet)
    assert result.returncode == 2 and not result.stdout


def run_style(packet):
    return subprocess.run([sys.executable, str(SCRIPT), "website-style"],
                          input=json.dumps(packet), text=True, capture_output=True)


def example_style():
    return json.loads((SCRIPT.parents[1] / "assets/website-flow/style-contract.example.json").read_text())


def test_style_regression_rejects_dark_blue_and_terminal():
    packet = example_style()
    result = json.loads(run_style(packet).stdout)
    assert result["audit_status"] == "failed"
    assert {(x["trait"], x["reason"]) for x in result["failures"]} == {
        ("background", "expected_exact_background"),
        ("visual-language", "rejected_trait_present"),
    }
    assert len(result["rules"]) == 2
    assert "#182d48" not in json.dumps(result)
    assert all(x["origin"] == "user" for x in result["rules"])


def test_style_unknown_is_not_a_pass_and_mixed_background_fails():
    packet = example_style()
    packet["observation"]["traits"] = {"background": ["#000000"]}
    result = json.loads(run_style(packet).stdout)
    assert result["audit_status"] == "not_verified"
    assert result["unobserved_traits"] == ["visual-language"]
    packet["observation"]["traits"]["visual-language"] = ["editorial"]
    result = json.loads(run_style(packet).stdout)
    assert result["audit_status"] == "matches_reported_observation"
    assert result["implementation_authorized"] is False
    assert result["visual_artifact_independently_verified"] is False
    packet["observation"]["traits"]["background"].append("#101a29")
    assert json.loads(run_style(packet).stdout)["audit_status"] == "failed"


def test_style_does_not_transfer_between_projects():
    packet = example_style()
    packet["project"] = "different-storefront"
    del packet["observation"]
    assert json.loads(run_style(packet).stdout)["audit_status"] == "no_explicit_constraints"
    packet["directions"].append({
        "project": "different-storefront", "origin": "user", "trait": "background",
        "value": "#FFF4E0", "rule": "require",
    })
    packet["observation"] = {"project": "different-storefront", "traits": {"background": ["#fff4e0"]}}
    result = json.loads(run_style(packet).stdout)
    assert result["audit_status"] == "matches_reported_observation"
    assert [rule["value"] for rule in result["rules"]] == ["#fff4e0"]


def test_current_user_overrides_conflicting_brand_only():
    packet = example_style()
    packet["directions"] += [
        {"project":"personal-portfolio","origin":"brand","trait":"background","value":"#ffffff","rule":"require"},
        {"project":"personal-portfolio","origin":"brand","trait":"visual-language","value":"editorial","rule":"require"},
    ]
    result = json.loads(run_style(packet).stdout)
    assert "editorial" in [r["value"] for r in result["rules"]]
    assert "#ffffff" not in [r["value"] for r in result["rules"]]
    assert {"origin":"brand","reason":"current_user_direction"} in result["excluded"]


def test_style_duplicate_current_preferences_are_not_silently_resolved():
    packet = example_style()
    packet["directions"].append({
        "project": "personal-portfolio", "origin": "user", "trait": "background",
        "value": "#ffffff", "rule": "require",
    })
    result = json.loads(run_style(packet).stdout)
    assert result["audit_status"] == "clarify_conflict"
    assert result["conflicts"] == ["background"]


def test_style_cross_project_observations_rejected_and_review_tracks_contract():
    packet = example_style()
    packet["observation"]["project"] = "unrelated"
    assert run_style(packet).returncode == 2
    packet["observation"]["project"] = packet["project"]
    digest = json.loads(run_style(packet).stdout)["style_contract_sha256"]
    review = example_packet()
    before = json.loads(review_packet(review).stdout)["review_id"]
    with_style = json.loads(review_packet({**review, "style_contract_sha256": digest}).stdout)
    assert with_style["review_id"] != before
    assert with_style["implementation_authorized"] is False


def run_experience(packet):
    return subprocess.run([sys.executable, str(SCRIPT), "experience-review"],
                          input=json.dumps(packet), text=True, capture_output=True)


def experience_example():
    return json.loads((SCRIPT.parents[1] / "assets/experience-trial/experience.example.json").read_text())


def test_experience_trial_not_approval_and_contextual_discovery():
    packet = experience_example()
    result = run_experience(packet)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["status"] == "ready_for_human_review"
    assert data["fictional_fixture"] is True
    assert data["independently_verified"] is False
    assert data["implementation_authorized"] is False


def test_experience_trial_decoration_does_not_pass():
    packet = experience_example()
    packet["proposal"]["result_kind"] = "decoration"
    packet["checks"]["discovery_changes"] = "fail"
    data = json.loads(run_experience(packet).stdout)
    assert data["status"] == "revise"
    assert set(data["revise"]) == {"visual_change_only", "discovery_changes"}


def test_experience_trial_distinguishes_unavailable_reference_and_missing_checks():
    packet = experience_example()
    packet["reference"]["access"] = "source_only"
    packet["proposal"]["content_origin"] = "unverified"
    packet["checks"]["keyboard"] = "not_run"
    data = json.loads(run_experience(packet).stdout)
    assert data["status"] == "needs_evidence"
    assert set(data["missing_evidence"]) == {
        "reference_interaction_not_observed_live", "content_not_verified", "keyboard",
    }


def test_experience_trial_requires_direct_path_and_actual_reference_change():
    packet = experience_example()
    packet["checks"]["direct_path_same_content"] = "fail"
    packet["reference"]["access"] = "browser_observed"
    packet["reference"]["before"] = packet["reference"]["after"]
    data = json.loads(run_experience(packet).stdout)
    assert data["status"] == "revise"
    assert set(data["revise"]) == {"direct_path_same_content", "no_recorded_reference_change"}
    packet["approved"] = True
    assert run_experience(packet).returncode == 2
