"""Transfer selected design decisions without transferring authority."""
from __future__ import annotations

import hashlib
import hmac
import json
import re

SCHEMA = "aria.design-handoff.v1"
KINDS = {"goal", "keep", "avoid", "open", "evidence"}
STAGES = {"idea", "experiment", "prototype", "shipped"}
ACTIONS = {"research", "revise-concept", "review-preview", "inspect-target"}
IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
SHA = re.compile(r"[0-9a-f]{64}")
META = {"project_id", "surface_id", "revision", "preview_sha256", "next_step"}
ROW = {"id", "kind", "text"}


def strict_json(raw):
    def fields(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("Duplicate JSON field")
            obj[key] = value
        return obj

    def invalid_constant(_):
        raise ValueError("Invalid JSON number")

    try:
        return json.loads(raw, object_pairs_hook=fields, parse_constant=invalid_constant)
    except (RecursionError, UnicodeError):
        raise ValueError("Invalid handoff JSON") from None


def match(pattern, value, message):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(message)
    return value


def identifier(value):
    return match(IDENTIFIER, value, "Expected an opaque project, surface or item ID")


def choice(value, choices, message):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(message)
    return value


def metadata(doc):
    revision = doc.get("revision")
    if type(revision) is not int or not 1 <= revision <= 1_000_000:
        raise ValueError("Expected a positive revision number")
    preview = doc.get("preview_sha256")
    next_step = choice(doc.get("next_step"), ACTIONS, "Unknown review-only next step")
    if preview is not None or next_step == "review-preview":
        match(SHA, preview, "Expected a SHA-256 for the exact preview")
    return {
        "project_id": identifier(doc.get("project_id")),
        "surface_id": identifier(doc.get("surface_id")),
        "revision": revision,
        "preview_sha256": preview,
        "next_step": next_step,
    }


def rows(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 24:
        raise ValueError("Expected 1–24 handoff items")
    seen, items = set(), []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("Expected a handoff item")
        key = identifier(item.get("id"))
        if key in seen:
            raise ValueError("Duplicate handoff item")
        seen.add(key)
        kind = choice(item.get("kind"), KINDS, "Unknown handoff item kind")
        expected = ROW | ({"stage"} if kind == "evidence" else set())
        if set(item) != expected:
            raise ValueError("Unexpected fields in selected handoff item")
        content = item.get("text")
        if (not isinstance(content, str) or not 1 <= len(content) <= 280
                or content != content.strip()
                or any(not char.isprintable() for char in content)):
            raise ValueError("Expected a single-line edited summary of up to 280 characters")
        row = {"id": key, "kind": kind, "text": content}
        if kind == "evidence":
            row["stage"] = choice(item.get("stage"), STAGES, "Unknown evidence stage")
        items.append(row)
    if sum(it["kind"] == "goal" for it in items) != 1:
        raise ValueError("Select exactly one visitor goal")
    return items


def digest(payload):
    canonical = json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def pack(doc):
    if not isinstance(doc, dict) or set(doc) != META | {"selected_ids", "items"}:
        raise ValueError("Use only the handoff input fields; do not include chats or files")
    candidates = doc["items"]
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 48:
        raise ValueError("Expected 1–48 candidate items")
    indexed = {}
    for item in candidates:
        if not isinstance(item, dict):
            raise ValueError("Expected a candidate item")
        key = identifier(item.get("id"))
        if key in indexed:
            raise ValueError("Duplicate candidate item")
        indexed[key] = item
    selected = doc["selected_ids"]
    if not isinstance(selected, list) or not 1 <= len(selected) <= 24:
        raise ValueError("Select 1–24 specific items")
    selected = [identifier(key) for key in selected]
    if len(set(selected)) != len(selected) or any(key not in indexed for key in selected):
        raise ValueError("Selection contains a duplicate or unknown item")
    picked = []
    for key in selected:
        row = indexed[key]
        if row.get("shareable") is not True:
            raise ValueError("Selection includes a non-shareable item")
        picked.append({k: v for k, v in row.items() if k != "shareable"})
    payload = {"schema_version": SCHEMA, **metadata(doc), "items": rows(picked)}
    return {**payload, "content_sha256": digest(payload)}


def resume(doc, project, surface, content_sha256):
    if (not isinstance(doc, dict) or set(doc) != META | {"schema_version", "items", "content_sha256"}
            or doc["schema_version"] != SCHEMA):
        raise ValueError("Unsupported version or unexpected field in handoff")
    meta = metadata(doc)
    if (meta["project_id"], meta["surface_id"]) != (project, surface):
        raise ValueError("Handoff project or surface does not match")
    expected = match(SHA, content_sha256, "Use the full hash from the selected handoff")
    reported = match(SHA, doc["content_sha256"], "Missing handoff content hash")
    clean_items = rows(doc["items"])
    payload = {"schema_version": SCHEMA, **meta, "items": clean_items}
    if not hmac.compare_digest(digest(payload), reported) or not hmac.compare_digest(reported, expected):
        raise ValueError("Handoff content changed or a different revision was selected")
    return {
        **payload, "content_sha256": reported,
        "status": "review-only",
        "preview_bytes_verified": False,
        "implementation_authorized": False,
        "publication_authorized": False,
    }
