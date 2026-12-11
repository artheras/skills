import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT))
from external_material import check_manifest  # noqa: E402


def cli(*args, raw=b""):
    return subprocess.run([sys.executable, str(SCRIPT / "design_packs.py"), *args],
                          input=raw, capture_output=True)


def materials(job, surface="web", stack="react-tailwind"):
    r = cli("external-materials", "--job", job, "--surface", surface, "--stack", stack)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_catalog_exposes_only_pinned_candidates_and_real_license_record():
    result = materials("review-before-submit")
    entry = result["materials"][0]
    assert entry["id"] == "shadcn-alert-dialog"
    assert entry["commit"] in entry["source_url"] and entry["commit"] in entry["license_url"]
    assert entry["license"] == "MIT"
    assert not result["source_bytes_verified"] and not result["implementation_authorized"]


def test_svg_needs_no_react_stack():
    assert materials("find-and-open-results", stack="other")["materials"][0]["id"] == "lucide-search"


@pytest.mark.parametrize("surface,stack", [("ios", "react-tailwind"), ("html-report", "other"), ("web", "other")])
def test_mismatched_platform_or_stack_does_not_offer_component(surface, stack):
    assert materials("review-before-submit", surface, stack)["status"] == "no-compatible-source"


def test_forged_or_changed_source_does_not_review_or_echo_payload():
    run = cli("external-review", "--id", "lucide-search", "--surface", "web", "--stack", "other",
              raw=b"<svg>private-working-copy</svg>")
    assert run.returncode == 2 and not run.stdout
    assert b"pinned version" in run.stderr and b"private-working-copy" not in run.stderr


def test_oversized_input_fails_before_review():
    result = cli("external-review", "--id", "lucide-search", "--surface", "web",
                 "--stack", "other", raw=b"x" * 65537)
    assert result.returncode == 2 and not result.stdout
    assert b"too large" in result.stderr


def test_unlisted_provider_is_not_resolved():
    run = cli("external-review", "--id", "extra-registry", "--surface", "web", "--stack", "other")
    assert run.returncode == 2 and not run.stdout and b"unavailable" in run.stderr


@pytest.mark.parametrize("change", [{}, {"registryDependencies": ["different-button"]},
                                    {"files": [{"path": "ui/demo.tsx", "target": "different.tsx"}]}])
def test_curated_manifest_constraints_even_when_payload_has_a_known_digest(change):
    doc = dict(name="demo", type="registry:ui", files=[{"path": "ui/demo.tsx", "target": ""}],
               dependencies=["example-lib"], registryDependencies=["button"])
    doc.update(change)
    raw = json.dumps(doc).encode()
    entry = dict(sha256=hashlib.sha256(raw).hexdigest(), format="registry-json", name="demo",
                 source_files=["ui/demo.tsx"], direct_packages=["example-lib"], registry_dependencies=["button"])
    if not change:
        assert check_manifest(entry, raw) is None
    else:
        with pytest.raises(ValueError, match="metadata differs"):
            check_manifest(entry, raw)
