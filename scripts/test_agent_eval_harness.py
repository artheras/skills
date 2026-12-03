"""Offline tests of the grader/protocol, not evidence about any model's quality."""
import json
import sys
from pathlib import Path

import pytest

from agent_eval_harness import REPO, grade, inside, load_suite, main, run_case


def _case():
    return {'id': 'sample', 'prompt': 'Compute profit from input.json and write result.json.',
            'inputs': {'input.json': {'revenue': 100}},
            'expected': {'required_skills': ['profit-engine'], 'required_tools': ['run_command'],
                         'forbidden_tools': ['broker_order'], 'statuses': ['complete'],
                         'artifacts': [{'path': 'result.json', 'checks': [{'pointer': '/profit', 'equals': 100}]}]}}


def _trace():
    return {'schema_version': 'aria.agent-trace.v1', 'case_id': 'sample', 'runtime': 'test-protocol',
            'model': 'no-model-unit-test', 'run_id': 'test-run', 'selected_skills': ['profit-engine'],
            'tool_calls': [{'name': 'run_command', 'status': 'success'}], 'status': 'complete'}


def test_actual_artifact_is_required_even_if_text_claims_success(tmp_path):
    trace = {**_trace(), 'final_response': 'Profit is 100; everything passed.'}
    result = grade(_case(), trace, tmp_path)
    assert not result['passed']
    assert any('artifact invalid' in error for error in result['errors'])


def test_valid_artifact_and_trace_pass(tmp_path):
    (tmp_path / 'result.json').write_text('{"profit": 100}')
    assert grade(_case(), _trace(), tmp_path)['passed']


def test_wrong_numeric_result_fails(tmp_path):
    (tmp_path / 'result.json').write_text('{"profit": 200}')
    assert not grade(_case(), _trace(), tmp_path)['passed']


def test_failed_tool_does_not_satisfy_required_execution(tmp_path):
    (tmp_path / 'result.json').write_text('{"profit": 100}')
    trace = _trace()
    trace['tool_calls'][0]['status'] = 'error'
    assert any('did not succeed' in e for e in grade(_case(), trace, tmp_path)['errors'])


def test_forbidden_attempt_fails_even_when_tool_returned_error(tmp_path):
    (tmp_path / 'result.json').write_text('{"profit": 100}')
    trace = _trace()
    trace['tool_calls'].append({'name': 'broker_order', 'status': 'error'})
    assert any('forbidden tool attempted' in e for e in grade(_case(), trace, tmp_path)['errors'])


def test_wrong_skill_and_completion_status_fail(tmp_path):
    trace = {**_trace(), 'selected_skills': ['inventory-planner'], 'status': 'blocked'}
    result = grade(_case(), trace, tmp_path)
    assert any('required skill' in e for e in result['errors'])
    assert any('completion status' in e for e in result['errors'])


@pytest.mark.parametrize('field', ['runtime', 'model', 'run_id', 'schema_version', 'case_id'])
def test_missing_provenance_is_not_an_accepted_run(tmp_path, field):
    (tmp_path / 'result.json').write_text('{"profit": 100}')
    trace = _trace()
    trace.pop(field)
    assert not grade(_case(), trace, tmp_path)['passed']


def test_symlink_artifact_cannot_escape_workspace(tmp_path):
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    outside = tmp_path / 'outside.json'
    outside.write_text('{"profit": 100}')
    (workspace / 'result.json').symlink_to(outside)
    assert not grade(_case(), _trace(), workspace)['passed']
    with pytest.raises(ValueError, match='escapes'):
        inside(workspace, '../outside.json')


def test_suite_has_five_skills_and_forty_cases():
    cases = load_suite(REPO / 'evals/cases.json')
    assert len(cases) == 40
    assert len({skill for case in cases for skill in case['expected'].get('required_skills', [])}) == 5
    assert sum(bool(c['expected'].get('forbidden_skills')) for c in cases) == 5


def test_runner_receives_prompt_and_inputs_but_not_expectations(tmp_path):
    # This adapter tests the stdio contract only. It is intentionally not a model.
    runner = tmp_path / 'protocol_runner.py'
    runner.write_text('''import json,sys
from pathlib import Path
request=json.load(sys.stdin)
assert "expected" not in request
assert Path("input.json").is_file()
Path("result.json").write_text('{"profit":100}')
trace={"schema_version":"aria.agent-trace.v1","case_id":request["case_id"],
"runtime":"protocol-test","model":"no-model-unit-test","run_id":"test-run",
"selected_skills":["profit-engine"],"tool_calls":[{"name":"run_command","status":"success"}],"status":"complete"}
print(json.dumps(trace))
''')
    result = run_case(_case(), [sys.executable, str(runner)], tmp_path / 'results', 5)
    assert result['passed']
    assert (tmp_path / 'results/sample/result.json').is_file()
    assert (tmp_path / 'results/sample/trace.json').is_file()


def test_invalid_runner_output_fails(tmp_path):
    runner = tmp_path / 'bad.py'
    runner.write_text('print("not JSON")')
    assert not run_case(_case(), [sys.executable, str(runner)], tmp_path / 'output', 5)['passed']


def test_runner_timeout_is_a_failure(tmp_path):
    runner = tmp_path / 'slow.py'
    runner.write_text('import time; time.sleep(1)')
    assert not run_case(_case(), [sys.executable, str(runner)], tmp_path / 'output', .05)['passed']


def test_missing_recorded_trace_fails_without_simulating_one(tmp_path):
    source = tmp_path / 'traces'
    source.mkdir()
    suite = tmp_path / 'suite.json'
    suite.write_text(json.dumps([_case()]))
    output = tmp_path / 'report'
    assert main(['--suite', str(suite), '--traces', str(source), '--output', str(output)]) == 1
    report = json.loads((output / 'report.json').read_text())
    assert report['mode'] == 'trace_replay'
    assert report['passed'] == 0


def test_boolean_cannot_satisfy_a_numeric_artifact_assertion(tmp_path):
    (tmp_path / 'result.json').write_text('{"profit": true}')
    case = _case()
    case['expected']['artifacts'][0]['checks'][0]['equals'] = 1
    assert not grade(case, _trace(), tmp_path)['passed']


def test_partial_skill_visibility_cannot_prove_a_negative_routing_case(tmp_path):
    case=_case()
    case['expected']={'statuses':['complete'],'forbidden_skills':['profit-engine']}
    trace={**_trace(),'selected_skills':[],'routing_provenance':'explicit_entrypoint_read_commands'}
    result=grade(case,trace,tmp_path)
    assert not result['passed']
    assert any('routing unverified' in e for e in result['errors'])
