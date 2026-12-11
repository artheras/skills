"""Resolve current-project style constraints and audit supplied observations."""

from __future__ import annotations

import hashlib
import json
import re

ORIGINS = ("user", "brand", "reference", "template", "inference")
RULES = ("require", "avoid", "suggest")


def slug(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value):
        raise ValueError("Use lowercase identifiers for projects, traits, and labels")
    return value


def style_value(trait, value):
    if trait == "background":
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Record a resolved solid background as a six-digit hex color")
        return value.lower()
    return slug(value)


def resolve_style(packet):
    if not isinstance(packet, dict) or not {"project", "directions"} <= packet.keys() or packet.keys() - {"project", "directions", "observation"}:
        raise ValueError("Supply project, directions, and an optional observation")
    project = slug(packet["project"])
    directions = packet["directions"]
    if not isinstance(directions, list) or len(directions) > 64:
        raise ValueError("Supply at most 64 style directions")

    declared, excluded = [], []
    for item in directions:
        if not isinstance(item, dict) or item.keys() != {"project", "origin", "trait", "value", "rule"}:
            raise ValueError("Each direction requires project, origin, trait, value, and rule")
        scope = slug(item["project"])
        origin = item["origin"]
        trait = slug(item["trait"])
        value = style_value(trait, item["value"])
        rule = item["rule"]
        if origin not in ORIGINS or rule not in RULES:
            raise ValueError("Unknown style origin or rule")
        normalized = {"origin": origin, "trait": trait, "value": value, "rule": rule}
        if scope != project:
            # A foreign preference is never passed through as a candidate.
            excluded.append({"origin": origin, "reason": "other_project"})
        elif origin not in ("user", "brand"):
            excluded.append({"origin": origin, "reason": "not_user_selected"})
        elif rule == "suggest":
            excluded.append({"origin": origin, "reason": "not_a_requirement"})
        else:
            declared.append(normalized)

    user_rules = [item for item in declared if item["origin"] == "user"]
    active = []
    for item in declared:
        overridden = item["origin"] == "brand" and any(
            user["trait"] == item["trait"] and (
                (user["value"] == item["value"] and user["rule"] != item["rule"])
                or (item["trait"] == "background" and item["rule"] == user["rule"] == "require")
            )
            for user in user_rules
        )
        if overridden:
            excluded.append({"origin": "brand", "reason": "current_user_direction"})
        elif item not in active:
            active.append(item)
    active.sort(key=lambda entry: (entry["trait"], entry["rule"], entry["value"], entry["origin"]))
    by_trait = {}
    for item in active:
        by_trait.setdefault(item["trait"], {"require": set(), "avoid": set()})[item["rule"]].add(item["value"])
    conflicts = [
        trait for trait, checks in by_trait.items()
        if checks["require"] & checks["avoid"] or (trait == "background" and len(checks["require"]) > 1)
    ]
    contract = {"project": project, "rules": active}
    digest = hashlib.sha256(json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    failures, unknown = [], []
    checked_observation = observe(packet["observation"], project) if "observation" in packet else None
    if conflicts:
        status = "clarify_conflict"
    elif not active:
        status = "no_explicit_constraints"
    elif checked_observation is None:
        status = "not_checked"
    else:
        for trait, checks in by_trait.items():
            values = checked_observation.get(trait)
            if not values:
                unknown.append(trait)
                continue
            if trait == "background" and checks["require"] and values != checks["require"]:
                failures.append({"trait": trait, "reason": "expected_exact_background"})
            elif not checks["require"] <= values:
                failures.append({"trait": trait, "reason": "required_trait_missing"})
            if checks["avoid"] & values:
                failures.append({"trait": trait, "reason": "rejected_trait_present"})
        status = "failed" if failures else "not_verified" if unknown else "matches_reported_observation"
    return {
        "schema_version": "aria.project-style.v1",
        "style_contract_sha256": digest,
        **contract,
        "excluded": excluded,
        "conflicts": conflicts,
        "audit_status": status,
        "failures": failures,
        "unobserved_traits": unknown,
        "implementation_authorized": False,
        "visual_artifact_independently_verified": False,
    }


def observe(data, project):
    if not isinstance(data, dict) or data.keys() != {"project", "traits"} or data["project"] != project:
        raise ValueError("Observation must identify the same project")
    traits = data["traits"]
    if not isinstance(traits, dict) or len(traits) > 24:
        raise ValueError("Provide at most 24 observed traits")
    recorded = {}
    for trait, values in traits.items():
        slug(trait)
        if not isinstance(values, list) or not 1 <= len(values) <= 12:
            raise ValueError("Only record a trait if it was actually observed")
        recorded[trait] = {style_value(trait, value) for value in values}
    return recorded
