import json
from pathlib import Path
import subprocess
import sys

import pytest

SKILL = Path(__file__).resolve().parents[1]
ENTRY = SKILL / "scripts" / "design_packs.py"
EXAMPLE = SKILL / "assets" / "website-flow" / "handoff-input.example.json"


@pytest.fixture
def source():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def cli(doc, *args):
    if not isinstance(doc, bytes):
        doc = json.dumps(doc).encode()
    return subprocess.run([sys.executable, str(ENTRY), *args], input=doc, capture_output=True)


def pack(source):
    run = cli(source, "handoff-pack")
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def resume(doc, *, project="ceramic-portfolio", surface="home", expected=None):
    return cli(doc, "handoff-resume", "--project", project, "--surface", surface,
               "--content-sha256", expected or doc["content_sha256"])


def rejected(run, message):
    assert run.returncode == 2
    assert not run.stdout and message in run.stderr
    assert b"Traceback" not in run.stderr


def test_exact_package_roundtrip_keeps_rules_but_not_private_text_or_permissions(source):
    doc = pack(source)
    assert "private" not in json.dumps(doc)
    assert "selected_ids" not in doc
    run = resume(doc)
    assert run.returncode == 0, run.stderr
    brief = json.loads(run.stdout)
    assert [it["id"] for it in brief["items"]] == source["selected_ids"]
    assert {it["kind"] for it in brief["items"]} == {"goal", "keep", "avoid", "open", "evidence"}
    assert brief["items"][3]["stage"] == "experiment"
    assert brief["status"] == "review-only"
    assert not any(brief[k] for k in ("preview_bytes_verified", "implementation_authorized", "publication_authorized"))


@pytest.mark.parametrize("project,surface", [("other-project", "home"), ("ceramic-portfolio", "contact")])
def test_cross_scope_not_resumed(source, project, surface):
    rejected(resume(pack(source), project=project, surface=surface), b"does not match")


def test_updated_design_cannot_resume_under_previous_review_hash(source):
    previous = pack(source)
    source["revision"] = 3
    source["items"][1]["text"] = "Use warm white for this revision."
    current = pack(source)
    rejected(resume(current, expected=previous["content_sha256"]), b"different revision")
    assert resume(current).returncode == 0


def test_changed_text_cannot_keep_original_fingerprint(source):
    doc = pack(source)
    doc["items"][2]["text"] = "Use the previously rejected aesthetic."
    rejected(resume(doc), b"content changed")


def test_recorded_preview_is_not_verification(source):
    source.update(next_step="review-preview", preview_sha256="1" * 64)
    preview = json.loads(resume(pack(source)).stdout)
    assert preview["preview_sha256"] == "1" * 64
    assert preview["preview_bytes_verified"] is False
    source["preview_sha256"] = None
    rejected(cli(source, "handoff-pack"), b"exact preview")


@pytest.mark.parametrize("field,value,message", [
    ("next_step", "publish", b"review-only next step"),
    ("next_step", [], b"review-only next step"),
    ("revision", True, b"positive revision"),
    ("selected_ids", ["goal", "private-note"], b"non-shareable"),
    ("selected_ids", ["goal", "goal"], b"duplicate or unknown"),
    ("selected_ids", ["goal", "missing"], b"duplicate or unknown"),
    ("selected_ids", ["contrast"], b"one visitor goal"),
    ("chat_history", "private material", b"do not include"),
])
def test_no_broad_selection_or_action(source, field, value, message):
    source[field] = value
    rejected(cli(source, "handoff-pack"), message)


def test_hidden_fields_in_selected_items_cannot_pass(source):
    source["items"][0]["private_note"] = "not selected separately"
    rejected(cli(source, "handoff-pack"), b"Unexpected fields")


def test_claimed_permissions_are_not_a_packet_field(source):
    doc = pack(source)
    doc["implementation_authorized"] = True
    rejected(resume(doc), b"unexpected field")


@pytest.mark.parametrize("bad,message", [
    (b'{"project_id":"a","project_id":"b"}', b"Duplicate JSON field"),
    (b'{"revision":NaN}', b"Invalid JSON number"),
    (b" " * 32769, b"input is too large"),
])
def test_bounded_unambiguous_json(bad, message):
    rejected(cli(bad, "handoff-pack"), message)


def test_non_object_at_extreme_nesting_is_rejected_without_traceback():
    result = cli(b"[" * 2000 + b"]" * 2000, "handoff-pack")
    assert result.returncode == 2 and not result.stdout
    assert b"Traceback" not in result.stderr
