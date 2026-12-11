"""Choose existing Skill resources by the job they do, not a house style."""
from style_contract import resolve_style, slug

# Ask the agent to map a real user action to one of these jobs. Do not infer
# the job from buzzwords or from a reference site's aesthetic.
ROUTES = {
    "show-project-proof": ("component", "change-evidence", "integration_guide", "Keeps proof, result and unverified claims separate."),
    "explain-product": ("pack", "product-launch", "preview_html", "Shows what the product does before decorative content."),
    "review-a-claim": ("pack", "research-workbench", "preview_html", "Keeps the claim and its source in the same workspace."),
    "read-a-report": ("pack", "editorial-report", "preview_html", "Prioritizes narrative reading and a print-friendly structure."),
    "find-and-open-results": ("component", "browse-detail", "integration_guide", "Preserves the search, selection and return path."),
    "explain-empty-search": ("component", "browse-detail", "no_match_svg", "Supports an actual no-match state when paired with corrective copy."),
    "review-before-submit": ("component", "decision-review", "integration_guide", "Makes the destination and consequence visible before confirmation."),
    "track-progress": ("component", "task-progress", "integration_guide", "Separates failed, in-flight, produced and verified states."),
    "save-a-form": ("component", "form-save", "integration_guide", "Keeps edits intact during a failed or in-flight save."),
    "show-feedback": ("component", "motion-feedback", "integration_guide", "Starts with persistent readable feedback instead of relying on motion."),
    "show-an-object": ("component", "material-objects", "porcelain_studio_png", "An editable object or still can support an actual object-focused explanation."),
    "explain-object-assembly": ("component", "relay-motion", "assembled_png", "Shows how parts relate; the assembled and expanded views work without motion."),
}
SURFACES = ("web", "ios", "desktop-native", "html-report")
CAPABILITIES = ("interactive-web", "image-assets", "video", "webgl", "motion")
MODEL_FIELDS = {"project", "directions", "surface", "jobs", "capabilities", "exclude_resources"}


def names(value, *, limit, allowed=None):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError("Invalid or too many material selections")
    normalized = [slug(item) for item in value]
    if len(set(normalized)) != len(normalized) or (allowed is not None and any(x not in allowed for x in normalized)):
        raise ValueError("Repeated or unsupported material selection")
    return normalized


def route_materials(packet, get_pack, get_component):
    if not isinstance(packet, dict) or set(packet) != MODEL_FIELDS:
        raise ValueError("Supply project, directions, surface, jobs, capabilities, and exclude_resources")
    surface = packet["surface"]
    if surface not in SURFACES:
        raise ValueError("Unsupported surface")
    caps = set(names(packet["capabilities"], limit=len(CAPABILITIES), allowed=CAPABILITIES))
    jobs = names(packet["jobs"], limit=4, allowed=ROUTES)
    excludes = set(names(packet["exclude_resources"], limit=24,
                         allowed={entry[1] for entry in ROUTES.values()}))
    style = resolve_style({"project": packet["project"], "directions": packet["directions"]})
    reply = {
        "schema_version": "aria.design-material-route.v1",
        "project": style["project"], "surface": surface,
        "style_contract_sha256": style["style_contract_sha256"], "rules": style["rules"],
        "conflicts": style["conflicts"], "materials": [], "alternatives": [],
        "reuse_existing_theme": True,
        "implementation_authorized": False, "visual_artifact_independently_verified": False,
    }
    if style["conflicts"]:
        return {**reply, "status": "clarify-project-style"}
    avoid = {r["value"] for r in style["rules"] if r["rule"] == "avoid"}
    media_blocked = bool(avoid & {"3d", "rendered-3d"})
    motion_allowed = "motion" in caps and not bool(avoid & {"motion", "animation"})
    # This is an asset shortlist, not CSS injection. Offer full layouts only
    # as reference structure, even when the platform can render the pack.
    for job in jobs:
        category, rid, role, reason = ROUTES[job]
        if rid in excludes:
            reply["alternatives"].append({"job": job, "reason": "resource-excluded", "use": "existing-project-components"})
            continue
        media = job in ("show-an-object", "explain-object-assembly")
        if surface == "html-report" and job not in ("read-a-report", "show-project-proof", "explain-product"):
            reply["alternatives"].append({"job": job, "reason": "report-is-not-an-interactive-app", "use": "print-friendly-text"})
            continue
        obj = get_pack(rid, "html-report" if rid == "editorial-report" else "web") if category == "pack" else get_component(rid)
        mode, keys = "layout-reference", ["preview_html"]
        if media:
            if media_blocked or "image-assets" not in caps:
                reply["alternatives"].append({"job": job, "reason": "3d-or-image-unavailable", "use": "plain-diagram-and-caption"})
                continue
            if job == "explain-object-assembly":
                mode, keys = "static-states", ["assembled_png", "expanded_png"]
                if motion_allowed and "video" in caps:
                    mode, keys = "optional-video-with-stills", ["mp4", *keys]
                elif motion_allowed and surface == "web" and {"interactive-web", "webgl"} <= caps:
                    mode, keys = "optional-model-with-stills", ["animated_glb", *keys]
            else:
                mode, keys = "static-image", [role]
                if motion_allowed and surface == "web" and {"interactive-web", "webgl"} <= caps:
                    mode, keys = "optional-model-with-still", ["porcelain_glb", role]
        elif job == "explain-empty-search":
            if "image-assets" not in caps:
                reply["alternatives"].append({"job": job, "reason": "images-unavailable", "use": "clear-recovery-copy"})
                continue
            mode, keys = "illustration-with-recovery-copy", [role]
        elif category == "component":
            mode, keys = "behavior-reference", [role]
            if surface == "web" and "interactive-web" in caps:
                mode, keys = "adapt-component-to-existing-theme", [role, "component", "stylesheet", "preview_html"]
        elif rid == "editorial-report" and surface == "html-report":
            mode, keys = "adapt-print-layout", ["preview_html", "stylesheet"]
        reply["materials"].append({
            "job": job, "id": rid, "mode": mode, "reason": reason, "license": obj["license"],
            "assets": {key: obj["assets"][key] for key in keys},
        })
    return {**reply, "status": "shortlist" if reply["materials"] else "no-bundled-match"}
