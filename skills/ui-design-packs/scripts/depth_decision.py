"""Recommend the lightest presentation that can answer a spatial question."""
from style_contract import resolve_style, slug

TASKS = ("atmosphere", "inspect-object", "understand-assembly", "read-evidence")
SURFACES = ("web", "ios", "desktop-native", "html-report")
CAPABILITIES = ("layered-preview", "webgl", "native-model")
FIELDS = {
    "project", "directions", "surface", "task", "capabilities", "depth_approved",
    "needs_spatial_interaction", "reduced_motion", "required_views", "fallback_views",
    "budget_bytes", "model",
}


def choices(value, limit, allowed=None):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError("Expected a bounded list of capabilities or views")
    ids = [slug(x) for x in value]
    if len(ids) != len(set(ids)) or (allowed and any(x not in allowed for x in ids)):
        raise ValueError("Unexpected or duplicate capability or view")
    return ids


def byte_count(value):
    if value is not None and (type(value) is not int or not 1 <= value <= 100_000_000):
        raise ValueError("Supply a positive byte count or null")
    return value


def depth_decision(doc):
    if not isinstance(doc, dict) or set(doc) != FIELDS:
        raise ValueError("Use the depth brief fields in the spatial design guide")
    surface, task = doc["surface"], doc["task"]
    if surface not in SURFACES or task not in TASKS:
        raise ValueError("Unknown surface or visual task")
    for field in ("depth_approved", "needs_spatial_interaction", "reduced_motion"):
        if type(doc[field]) is not bool:
            raise ValueError("Depth, interaction and reduced-motion inputs must be booleans")
    caps = set(choices(doc["capabilities"], len(CAPABILITIES), CAPABILITIES))
    missing = sorted(set(choices(doc["required_views"], 8)) - set(choices(doc["fallback_views"], 8)))
    if doc["needs_spatial_interaction"] and task in ("inspect-object", "understand-assembly") and not doc["required_views"]:
        raise ValueError("A spatial task needs explicit essential views or states")
    budget = byte_count(doc["budget_bytes"])
    model = doc["model"]
    if model is not None:
        if (not isinstance(model, dict) or set(model) != {"project", "format", "bytes", "rights_reviewed"}
                or model["format"] not in ("glb", "usdz") or type(model["rights_reviewed"]) is not bool):
            raise ValueError("Use scoped GLB/USDZ metadata or null")
        slug(model["project"])
        byte_count(model["bytes"])
    style = resolve_style({"project": doc["project"], "directions": doc["directions"]})
    avoid = {row["value"] for row in style["rules"] if row["rule"] == "avoid"}
    reasons, mode = [], "flat-or-static"
    if style["conflicts"]:
        mode, reasons = "hold-for-style-clarification", ["project-style-conflict"]
    elif task == "read-evidence":
        reasons = ["read-and-check-numbers-without-depth"]
    elif not doc["depth_approved"] or avoid & {"depth", "3d", "rendered-3d"}:
        reasons = ["current-project-did-not-select-depth"]
    elif doc["reduced_motion"] or avoid & {"animation", "motion"}:
        reasons = ["respect-motion-preference"]
    elif task == "atmosphere":
        if "layered-preview" in caps and surface != "html-report":
            mode, reasons = "layered-2-5d", ["depth-is-atmosphere-not-inspection"]
        else:
            reasons = ["layered-view-unavailable-on-target"]
    elif not doc["needs_spatial_interaction"]:
        reasons = ["fixed-views-answer-the-question"]
    else:
        support = (surface == "web" and "webgl" in caps) or (
            surface in ("ios", "desktop-native") and "native-model" in caps)
        if not support:
            reasons.append("target-renderer-unavailable")
        if missing:
            reasons.append("essential-static-views-missing")
        if model is None or model["project"] != style["project"] or not model["rights_reviewed"]:
            reasons.append("no-rights-reviewed-model-for-this-project")
        elif surface == "web" and model["format"] != "glb":
            reasons.append("web-model-format-not-supported")
        elif budget is None or model["bytes"] is None:
            reasons.append("model-byte-budget-not-demonstrated")
        elif model["bytes"] > budget:
            reasons.append("model-exceeds-project-budget")
        if not reasons:
            mode, reasons = "interactive-3d", ["viewpoint-reveals-essential-geometry"]
    return {
        "schema_version": "aria.ui.depth-decision.v1",
        "project": style["project"], "surface": surface, "task": task,
        "mode": mode, "reasons": reasons, "rules": style["rules"],
        "style_conflicts": style["conflicts"], "reuse_existing_theme": True,
        "missing_fallback_views": missing,
        "fallback": {
            "kind": "labeled-static-views-and-text" if doc["required_views"] else "static-content",
            "complete_as_reported": not missing,
        },
        "load_enhancement_after_content": mode in ("layered-2-5d", "interactive-3d"),
        "model_bytes_independently_verified": False,
        "fallback_content_independently_verified": False,
        "implementation_authorized": False,
    }
