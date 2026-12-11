"""Offline, metadata-only review of two curated external sources."""
import hashlib
import json

from material_route import ROUTES, SURFACES

SCHEMA = "aria.external-materials.v1"
STACKS = ("react-tailwind", "other")


def catalog(assets):
    data = json.loads((assets / "external-materials.json").read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA:
        raise ValueError("Unsupported external material catalog")
    return data["entries"]


def compatible(entry, surface, stack):
    return surface == "web" and entry["stack"] in ("any-web", stack)


def details(entry):
    def url(subdomain, path):
        return (f"https://{subdomain}/{entry['repository']}/{entry['commit']}/{path}"
                if subdomain == "raw.githubusercontent.com"
                else f"https://github.com/{entry['repository']}/blob/{entry['commit']}/{path}")

    return {
        "id": entry["id"], "job": entry["job"], "reason": entry["reason"],
        "stack": entry["stack"], "commit": entry["commit"],
        "source_url": url("github.com", entry["path"]),
        "source_download_url": url("raw.githubusercontent.com", entry["path"]),
        "source_sha256": entry["sha256"],
        "license": entry["license"], "license_url": url("github.com", entry["license_path"]),
        "license_sha256": entry["license_sha256"],
    }


def list_external(assets, job, surface, stack):
    if job not in ROUTES or surface not in SURFACES or stack not in STACKS:
        raise ValueError("Unsupported project job, surface or stack")
    result = [details(x) for x in catalog(assets) if x["job"] == job and compatible(x, surface, stack)]
    return {
        "schema_version": SCHEMA, "status": "candidates" if result else "no-compatible-source",
        "materials": result, "source_bytes_verified": False,
        "implementation_authorized": False,
    }


def check_manifest(entry, raw):
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("Source bytes do not match the pinned version; do not import")
    if entry["format"] == "registry-json":
        item = json.loads(raw)
        if (item.get("name") != entry["name"]
                or item.get("type") != "registry:ui"
                or [file.get("path") for file in item.get("files", [])] != entry["source_files"]
                or any(file.get("target") for file in item.get("files", []))
                or item.get("dependencies", []) != entry["direct_packages"]
                or item.get("registryDependencies", []) != entry["registry_dependencies"]):
            raise ValueError("Registry metadata differs from the curated record; do not import")
    elif entry["format"] != "svg":
        raise ValueError("Unsupported upstream format")


def review_external(assets, name, surface, stack, raw):
    found = [x for x in catalog(assets) if x["id"] == name and compatible(x, surface, stack)]
    if len(found) != 1:
        raise ValueError("External material is unavailable for this surface or stack")
    entry = found[0]
    check_manifest(entry, raw)
    return {
        "schema_version": "aria.external-material-review.v1",
        "status": "review-only", "material": details(entry),
        "source_files": entry["source_files"], "direct_packages": entry["direct_packages"],
        "registry_dependencies": entry["registry_dependencies"],
        "source_bytes_verified": True,
        "dependency_graph_verified": False, "license_automatically_determined": False,
        "project_destinations_verified": False, "implementation_authorized": False,
        "next_step": "Inspect the named sources, review transitive dependencies and license notices, and show target paths and conflicts before asking for approval.",
    }
