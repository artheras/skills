import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "assets" / "website-flow" / "context-brief.md"
ENTRY = ROOT / "scripts" / "design_packs.py"


@pytest.fixture
def packet():
    return json.loads(re.search(r"```json\n(.*?)\n```", GUIDE.read_text(encoding="utf-8"), re.S)[1])


def run(packet):
    return subprocess.run([sys.executable, str(ENTRY), "website-context"],
                          input=json.dumps(packet).encode(), capture_output=True, check=False)


def result(packet):
    process = run(packet)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def test_chat_to_experience_proof_without_echo_or_permissions(packet):
    review = result(packet)
    assert review["candidates"] == [{"id": "compare-firing", "origin": "kiln-move",
                                     "research": "firing-test", "artifact": "tile-pair",
                                     "stage": "experiment"}]
    assert not review["facts_independently_verified"]
    assert not review["implementation_authorized"]
    assert not review["publication_authorized"]
    assert b"move prompted" not in run(packet).stdout


@pytest.mark.parametrize("overrides", [
    {"project_id": "another-project"}, {"show_in_preview": False}, {"sensitive": True},
    {"confirmed": False}, {"source": "inference"}, {"source": "public-project", "show_in_preview": False},
    {"show_in_preview": "true"}, {"sensitive": None},
])
def test_only_confirmed_audience_scoped_facts(packet, overrides):
    packet["facts"][0].update(overrides)
    review = result(packet)
    assert review["status"] == "neutral-preview-or-one-question"
    assert review["omitted_fact_count"] == 1
    assert "kiln-move" not in json.dumps(review)


def test_does_not_turn_prototype_artifact_into_release_proof(packet):
    packet["facts"][1]["stage"] = "shipped"
    packet["facts"][2]["stage"] = "prototype"
    assert result(packet)["candidates"] == []


def test_different_project_can_lead_with_a_research_constraint_not_a_biography(packet):
    packet["facts"][0].update(kind="research", stage="idea")
    assert result(packet)["candidates"][0]["stage"] == "experiment"


def test_missing_context_does_not_require_inventing_a_story():
    assert result({"project_id": "new-project"})["candidates"] == []


def test_no_same_fact_masquerading_as_origin_and_decision(packet):
    packet["hooks"][0]["origin"] = packet["hooks"][0]["research"]
    assert result(packet)["candidates"] == []


def test_flow_exposes_guide_before_writes():
    output = subprocess.check_output([sys.executable, str(ENTRY), "website-flow",
                                      "--kind", "company", "--brief", "Field notes"])
    flow = json.loads(output)
    assert Path(flow["assets"]["context_guide"]) == GUIDE
    assert not flow["implementation_authorized"]


@pytest.mark.parametrize("packet", [[], {"project_id": "test", "facts": [None]},
                                    {"project_id": "test", "hooks": [{}]}])
def test_malformed_packet_is_a_cli_error(packet):
    process = run(packet)
    assert process.returncode == 2 and not process.stdout
    assert b"Traceback" not in process.stderr
