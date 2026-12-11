"""Check a curated, project-scoped design brief. Does not read chat history."""
import re

ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
KINDS = {"experience", "research", "artifact"}
STAGES = {"idea", "experiment", "prototype", "shipped"}
SOURCES = {"user-chat", "approved-material", "public-project", "inference"}


def records(packet, key, limit):
    value = packet.get(key, [])
    if not isinstance(value, list) or len(value) > limit or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"Invalid {key}")
    return value


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("Expected an opaque lowercase identifier")
    return value


def short_text(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 280:
        raise ValueError(f"Expected bounded {key}")
    return value.strip()


def website_context(packet):
    if not isinstance(packet, dict):
        raise ValueError("Expected a context packet object")
    project = identifier(packet.get("project_id"))
    eligible = {}
    seen = set()
    facts = records(packet, "facts", 32)
    for item in facts:
        key = identifier(item.get("id"))
        if key in seen:
            raise ValueError("Duplicate fact identifier")
        seen.add(key)
        scope = identifier(item.get("project_id"))
        kind, source, stage = (item.get(k) for k in ("kind", "source", "stage"))
        if any(not isinstance(it, str) for it in (kind, source, stage)):
            raise ValueError("Invalid fact metadata")
        if kind not in KINDS or source not in SOURCES:
            raise ValueError("Invalid fact kind or source")
        if (kind == "experience" and stage != "not-applicable") or (kind != "experience" and stage not in STAGES):
            raise ValueError("Invalid research stage")
        if (scope == project and source != "inference"
                and item.get("confirmed") is True and item.get("show_in_preview") is True
                and item.get("sensitive") is False):
            eligible[key] = (kind, stage)
    candidates = []
    seen = set()
    for hook in records(packet, "hooks", 8):
        key = identifier(hook.get("id"))
        if key in seen:
            raise ValueError("Duplicate hook identifier")
        seen.add(key)
        origin, research, artifact = (identifier(hook.get(k)) for k in ("origin", "research", "artifact"))
        # Ask the design agent to articulate these choices, but do not echo the
        # prose: a validator cannot tell whether it contains undisclosed facts.
        for field in ("connection", "visitor_action", "discovery", "direct_path"):
            short_text(hook, field)
        if not {origin, research, artifact} <= eligible.keys() or research == artifact:
            continue
        kind, stage = eligible[research]
        if eligible[origin][0] not in {"experience", "research"} or kind != "research" or eligible[artifact][0] != "artifact":
            continue
        proof_stage = eligible[artifact][1]
        if len({origin, research, artifact}) != 3 or stage != proof_stage:
            continue
        candidates.append({"id": key, "origin": origin, "research": research,
                           "artifact": artifact, "stage": stage})
    return {
        "schema_version": "aria.website-design-context.v1",
        "status": "candidates-for-editorial-review" if candidates else "neutral-preview-or-one-question",
        "candidates": candidates,
        "omitted_fact_count": len(facts) - len(eligible),
        "facts_independently_verified": False,
        "implementation_authorized": False,
        "publication_authorized": False,
    }
