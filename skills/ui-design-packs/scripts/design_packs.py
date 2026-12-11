"""Discover bundled design assets without accessing or changing a user project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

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
    select = commands.add_parser("resolve")
    select.add_argument("id")
    select.add_argument("--target", required=True, choices=TARGETS)
    args = parser.parse_args(argv)
    if bool(args.command) == args.demo:
        parser.error("Choose list, references, components, study, resolve, or --demo")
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
