"""Check declared experience evidence without claiming independent UX judgment."""

from __future__ import annotations

CHECKS = ("discovery_changes", "direct_path_same_content", "keyboard", "reduced_motion")
STATES = ("pass", "fail", "not_run")


def text(value, cap=600):
    return isinstance(value, str) and 0 < len(value.strip()) <= cap


def experience_review(packet):
    keys = {"reference", "proposal", "checks"}
    if not isinstance(packet, dict) or packet.keys() != keys:
        raise ValueError("Expected reference, proposal, and checks")
    ref = packet["reference"]
    ref_fields = {"access", "source", "action", "before", "after", "inference"}
    if not isinstance(ref, dict) or ref.keys() != ref_fields:
        raise ValueError("Record reference access, source, action, observed states and inference")
    if ref["access"] not in ("browser_observed", "source_only", "training_fixture"):
        raise ValueError("Unknown reference access")
    for field in ref_fields - {"access"}:
        if not text(ref[field]):
            raise ValueError(f"Missing reference {field}")
    proposal = packet["proposal"]
    fields = {"action", "result", "value_here", "loss_if_removed", "direct_path", "result_kind", "content_origin"}
    if not isinstance(proposal, dict) or proposal.keys() != fields:
        raise ValueError("Record the proposed action, discovery, project-specific value, removal result and direct route")
    if proposal["result_kind"] not in ("content", "relationship", "decoration"):
        raise ValueError("Unknown proposed result kind")
    if proposal["content_origin"] not in ("owned", "authorized", "fixture", "unverified"):
        raise ValueError("Unknown proposed content origin")
    for field in fields - {"result_kind", "content_origin"}:
        if not text(proposal[field]):
            raise ValueError(f"Missing proposal {field}")
    checks = packet["checks"]
    if not isinstance(checks, dict) or checks.keys() != set(CHECKS) or any(checks[key] not in STATES for key in CHECKS):
        raise ValueError("Each required behavior check must be pass, fail, or not_run")
    revisions, pending = [], []
    if proposal["result_kind"] == "decoration":
        revisions.append("visual_change_only")
    if ref["access"] == "browser_observed" and ref["before"].strip() == ref["after"].strip():
        revisions.append("no_recorded_reference_change")
    if ref["access"] == "source_only":
        pending.append("reference_interaction_not_observed_live")
    if proposal["content_origin"] == "unverified":
        pending.append("content_not_verified")
    for key in CHECKS:
        if checks[key] == "fail":
            revisions.append(key)
        if checks[key] == "not_run":
            pending.append(key)
    return {
        "schema_version": "aria.experience-review.v1",
        "status": "revise" if revisions else "needs_evidence" if pending else "ready_for_human_review",
        "revise": revisions,
        "missing_evidence": pending,
        "fictional_fixture": ref["access"] == "training_fixture" or proposal["content_origin"] == "fixture",
        "independently_verified": False,
        "implementation_authorized": False,
    }
