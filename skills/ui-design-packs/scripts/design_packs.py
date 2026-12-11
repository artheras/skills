"""Discover bundled design assets without accessing or changing a user project."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from depth_decision import depth_decision
from design_handoff import pack, resume, strict_json
from experience_trial import experience_review
from external_material import STACKS, list_external, review_external
from material_route import ROUTES, SURFACES as MATERIAL_SURFACES, route_materials
from style_contract import resolve_style
from website_context import website_context

ASSETS = Path(__file__).resolve().parents[1] / "assets"
TARGETS = ("web", "html-report")
ATLAS = ASSETS / "reference-atlas"
SURFACES = ("workspace", "website", "workflow", "native")


def references(surface=None):
    data = json.loads((ATLAS / "patterns.json").read_text(encoding="utf-8"))
    if data.get("schema_version") != "aria.design-reference-atlas.v1":
        raise ValueError("Unsupported reference atlas catalog")
    preview = ATLAS / "index.html"
    if not preview.is_file():
        raise ValueError("Incomplete reference atlas")
    return {
        **data,
        "preview_html": str(preview),
        "patterns": [
            reference_entry(item)
            for item in data["patterns"]
            if surface in (None, item["surface"])
        ],
    }



def component_catalog(component_id=None):
    data = json.loads((ASSETS / "components.json").read_text(encoding="utf-8"))
    if data.get("schema_version") != "aria.ui-components.v1":
        raise ValueError("Unsupported component catalog")
    components = []
    for entry in data["components"]:
        if component_id not in (None, entry["id"]):
            continue
        files = {}
        for key, path in entry["assets"].items():
            resource = (ASSETS / path).resolve()
            if not resource.is_relative_to(ASSETS.resolve()) or not resource.is_file():
                raise ValueError(f"Incomplete component: {entry['id']} ({key})")
            files[key] = str(resource)
        components.append({**entry, "assets": files})
    if component_id is not None and len(components) != 1:
        raise ValueError(f"Unknown component: {component_id}. Run components for available IDs.")
    return {**data, "components": components}


def reference_entry(item):
    entry = {**item, "preview_fragment": f"#{item['id']}"}
    if item["id"] == "review-before-commit":
        component = component_catalog("decision-review")["components"][0]
        entry["implementation"] = {key: component[key] for key in ("target", "license", "assets")}
    return entry


def catalog():
    data = json.loads((ASSETS / "packs.json").read_text(encoding="utf-8"))
    if data.get("schema_version") != "aria.ui-design-packs.v1":
        raise ValueError("Unsupported design pack catalog")
    return data


def resolve(packs, pack_id, target):
    for pack in packs:
        if pack["id"] == pack_id:
            if pack["target"] != target:
                raise ValueError(f"{pack_id} supports {pack['target']}, not {target}")
            folder = ASSETS / pack["id"]
            assets = {
                "preview_html": folder / "index.html",
                "stylesheet": folder / "pack.css",
                "preview_controls": ASSETS / "compare.js",
            }
            if pack_id == "research-workbench":
                assets.update(
                    component=folder / "review-panel.js",
                    integration_guide=folder / "integration.md",
                    art_direction=folder / "art-direction.md",
                )
            if any(not path.is_file() for path in assets.values()):
                raise ValueError(f"Incomplete bundled pack: {pack_id}")
            return {
                **pack,
                "license": "Apache-2.0",
                "assets": {name: str(path) for name, path in assets.items()},
            }
    raise ValueError(f"Unknown design pack: {pack_id}. Run list for available IDs.")


def study(brief):
    brief = brief.strip()
    if not brief or len(brief) > 500:
        raise ValueError("Supply a brief of 1–500 characters")
    folder = ASSETS / "design-study"
    study_assets = {
        "preview_html": folder / "index.html",
        "fixture": folder / "fixture.js",
        "trial_guide": folder / "trial.md",
    }
    if any(not path.is_file() for path in study_assets.values()):
        raise ValueError("Incomplete bundled design study")
    return {
        "schema_version": "aria.ui-design-study.v1",
        "brief": brief,
        "mode": "fixed_offline_example",
        "custom_generation": False,
        "dataset": "synthetic_fy2026_claims",
        "primary_task": "Find the flagged gross margin and open its source reference.",
        "directions": [
            {"id": "workbench", "hierarchy": "claims_first", "audience": "analyst"},
            {"id": "briefing", "hierarchy": "finding_first", "audience": "reviewer"},
            {"id": "mixed", "hierarchy": "workbench_intro_finding_first", "audience": "analyst_and_reviewer"},
        ],
        "assets": {name: str(path) for name, path in study_assets.items()},
    }


def material_study():
    folder = ASSETS / "material-study"
    paths = {"preview_html": "index.html", "guide": "guide.md", "editable_source": "scene.mjs"}
    stages = [
        ("blockout", "01-blockout.webp", "same-front-camera"),
        ("structure-and-contact", "02-structure.webp", "same-front-camera"),
        ("walnut-finish", "03-walnut.webp", "same-front-camera"),
        ("rear-detail", "04-rear.webp", "different-rear-camera"),
    ]
    names = [*paths.values(), *(file for _, file, _ in stages)]
    if any(not (folder / name).is_file() for name in names):
        raise ValueError("Incomplete material and light study")
    return {
        "schema_version": "aria.ui.material-study.v1",
        "mode": "original-fictional-offline-renders",
        "license": "Apache-2.0",
        "subject": "fictional-walnut-cabinet",
        "assets": {key: str(folder / value) for key, value in paths.items()},
        "stages": [{"id": key, "image": str(folder / file), "camera": view}
                   for key, file, view in stages],
        "custom_generation": False,
        "implementation_authorized": False,
    }


def website_flow(kind, brief):
    brief = brief.strip()
    if not brief or len(brief) > 500:
        raise ValueError("Supply a brief of 1–500 characters")
    folder = ASSETS / "website-flow"
    paths = {
        "preview_html": folder / "index.html",
        "workflow": folder / "workflow.md",
        "packet_example": folder / "review-packet.example.json",
        "style_guide": folder / "style-contract.md",
        "context_guide": folder / "context-brief.md",
        "style_example": folder / "style-contract.example.json",
        "experience_protocol": ASSETS / "experience-trial" / "protocol.md",
        "experience_preview": ASSETS / "experience-trial" / "index.html",
        "experience_example": ASSETS / "experience-trial" / "experience.example.json",
    }
    if any(not file.is_file() for file in paths.values()):
        raise ValueError("Incomplete website workflow bundle")
    return {
        "schema_version": "aria.website-design-flow.v1",
        "kind": kind, "brief": brief, "stage": "research",
        "primary_actions_to_choose_from": {
            "personal": ["see selected work", "contact the person"],
            "company": ["understand the product", "see proof", "request a demo"],
        }[kind],
        "preview_query": f"?kind={kind}",
        "assets": {key: str(file) for key, file in paths.items()},
        "implementation_authorized": False,
    }


def website_review(packet):
    """Validate metadata only. An untrusted packet cannot approve work."""
    keys = {"kind", "brief", "revision", "choice", "scope", "keep", "change", "previews"}
    if not isinstance(packet, dict) or not keys <= packet.keys() or packet.keys() - (keys | {"style_contract_sha256"}):
        raise ValueError("Unexpected review packet fields")
    if "style_contract_sha256" in packet:
        style_hash = packet["style_contract_sha256"]
        if not isinstance(style_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", style_hash):
            raise ValueError("Invalid style contract SHA-256")

    def text(value, limit=500):
        return isinstance(value, str) and 0 < len(value.strip()) <= limit

    if packet["kind"] not in ("personal", "company") or not text(packet["brief"]):
        raise ValueError("Expected personal/company and a nonempty brief")
    if type(packet["revision"]) is not int or not 1 <= packet["revision"] <= 999:
        raise ValueError("Expected an integer revision from 1 to 999")
    if not text(packet["choice"], 70):
        raise ValueError("Identify the chosen direction or explicitly name the combined regions")
    for key in ("scope", "keep", "change"):
        value = packet[key]
        if not isinstance(value, list) or not 1 <= len(value) <= 12 or not all(text(x, 200) for x in value):
            raise ValueError(f"Provide 1–12 clear entries for {key}")
    previews = packet["previews"]
    if not isinstance(previews, dict) or previews.keys() != {"desktop", "mobile"}:
        raise ValueError("Exactly two delivered previews are required")
    for device, minimum, maximum in (("desktop", 900, 3840), ("mobile", 240, 600)):
        fields = previews[device]
        if not isinstance(fields, dict) or fields.keys() != {"asset", "width", "sha256"}:
            raise ValueError(f"Missing {device} artifact, width or hash")
        if not text(fields["asset"], 200) or type(fields["width"]) is not int or not minimum <= fields["width"] <= maximum:
            raise ValueError(f"Invalid {device} artifact name or preview width")
        digest = fields["sha256"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid {device} SHA-256")
    if previews["desktop"]["sha256"] == previews["mobile"]["sha256"]:
        raise ValueError("Provide distinct rendered desktop and mobile previews")
    digest = hashlib.sha256(json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "schema_version": "aria.website-design-review.v1",
        "review_id": f"site-r{packet['revision']}-{digest[:16]}",
        "packet_sha256": digest,
        "scope": packet["scope"],
        "state": "awaiting_user_approval",
        "implementation_authorized": False,
        "artifacts_verified": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    commands = parser.add_subparsers(dest="command")
    list_command = commands.add_parser("list")
    list_command.add_argument("--target", choices=TARGETS)
    reference_search = commands.add_parser("references")
    reference_search.add_argument("--surface", choices=SURFACES)
    component_search = commands.add_parser("components")
    component_search.add_argument("--id")
    study_command = commands.add_parser("study")
    study_command.add_argument("--brief", required=True)
    flow = commands.add_parser("website-flow")
    flow.add_argument("--kind", required=True, choices=("personal", "company"))
    flow.add_argument("--brief", required=True)
    commands.add_parser("experience-review", help="Check recorded interaction evidence from stdin")
    commands.add_parser("website-style", help="Resolve current-project style rules and compare supplied observations")
    commands.add_parser("website-context", help="Check curated conversation context and story candidates from stdin")
    commands.add_parser("materials-for-project", help="Shortlist existing materials from a scoped project brief")
    commands.add_parser("website-review", help="Validate a bounded review packet from stdin without authorizing changes")
    ext = commands.add_parser("external-materials", help="List compatible pinned third-party candidates without downloading them")
    ext.add_argument("--job", required=True, choices=ROUTES)
    review = commands.add_parser("external-review", help="Verify provided upstream bytes and report a read-only import plan")
    review.add_argument("--id", required=True)
    for related in (ext, review):
        related.add_argument("--surface", required=True, choices=MATERIAL_SURFACES)
        related.add_argument("--stack", required=True, choices=STACKS)
    commands.add_parser("depth-for-project", help="Choose flat, layered, or 3D presentation from a scoped brief")
    commands.add_parser("material-study", help="Open a fixed material and lighting calibration study")
    commands.add_parser("handoff-pack", help="Build a shareable design handoff locally from explicitly selected items")
    handoff = commands.add_parser("handoff-resume", help="Check a selected handoff and recover a review-only brief")
    handoff.add_argument("--project", required=True)
    handoff.add_argument("--surface", required=True)
    handoff.add_argument("--content-sha256", required=True)
    select = commands.add_parser("resolve")
    select.add_argument("id")
    select.add_argument("--target", required=True, choices=TARGETS)
    args = parser.parse_args(argv)
    if bool(args.command) == args.demo:
        parser.error("Choose list, references, components, study, website-flow, website-style, website-context, website-review, experience-review, materials-for-project, external-materials, external-review, depth-for-project, material-study, handoff-pack, handoff-resume, resolve, or --demo")
    try:
        data = catalog()
        packs = data["packs"]
        if args.demo:
            if not packs or len({pack["id"] for pack in packs}) != len(packs):
                raise ValueError("Expected nonempty catalog with unique IDs")
            result = {"resolved": [resolve(packs, p["id"], p["target"]) for p in packs]}
        elif args.command == "list":
            result = {
                **data,
                "gallery": str(ASSETS / "index.html"),
                "packs": [p for p in packs if args.target in (None, p["target"])],
            }
        elif args.command == "references":
            result = references(args.surface)
        elif args.command == "website-flow":
            result = website_flow(args.kind, args.brief)
        elif args.command in ("website-review", "website-style", "experience-review", "website-context", "materials-for-project", "depth-for-project"):
            raw = sys.stdin.buffer.read(32769)
            if len(raw) > 32768:
                raise ValueError("Review packet is too large")
            packet = json.loads(raw)
            result = {
                "website-review": website_review, "website-style": resolve_style,
                "experience-review": experience_review, "website-context": website_context,
                "depth-for-project": depth_decision,
                "materials-for-project": lambda value: route_materials(
                    value, lambda name, target: resolve(packs, name, target),
                    lambda name: component_catalog(name)["components"][0]),
            }[args.command](packet)
        elif args.command in ("handoff-pack", "handoff-resume"):
            raw = sys.stdin.buffer.read(32769)
            if len(raw) > 32768:
                raise ValueError("Handoff input is too large")
            packet = strict_json(raw)
            result = (pack(packet) if args.command == "handoff-pack" else
                      resume(packet, args.project, args.surface, args.content_sha256))
        elif args.command == "external-materials":
            result = list_external(ASSETS, args.job, args.surface, args.stack)
        elif args.command == "external-review":
            raw = sys.stdin.buffer.read(65537)
            if len(raw) > 65536:
                raise ValueError("External material is too large for review")
            result = review_external(ASSETS, args.id, args.surface, args.stack, raw)
        elif args.command == "material-study":
            result = material_study()
        elif args.command == "study":
            result = study(args.brief)
        elif args.command == "components":
            result = component_catalog(args.id)
        else:
            result = {
                "schema_version": data["schema_version"],
                "pack": resolve(packs, args.id, args.target),
            }
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
