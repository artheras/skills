"""Protocol parsing tests; no model calls or canned model-quality scores."""
import json
import pytest
from codex_eval_runner import parse_events, run


def events(*items):
    return '\n'.join(json.dumps(x) for x in items)


def test_actual_command_and_patch_events_become_trace_evidence():
    stream=events({'type':'thread.started','thread_id':'real-runtime-id'},
                  {'type':'item.completed','item':{'type':'command_execution','command':'cat .agents/skills/profit-engine/SKILL.md','status':'completed','exit_code':0,'aggregated_output':'---\nname: profit-engine\n---\n# Profit Engine'}},
                  {'type':'item.completed','item':{'type':'file_change','status':'completed'}},
                  {'type':'turn.completed','usage':{'input_tokens':20,'output_tokens':10}})
    trace=parse_events(stream,'case','target-model','codex version',{'status':'complete','findings':[]})
    assert trace['run_id']=='real-runtime-id'
    assert trace['selected_skills']==['profit-engine']
    assert {x['name'] for x in trace['tool_calls']}=={'read_file','run_command','write_file'}
    assert trace['usage']['input_tokens']==20


def test_failed_skill_read_is_not_a_successful_selection():
    stream=events({'type':'thread.started','thread_id':'id'},
                  {'type':'item.completed','item':{'type':'command_execution','command':'cat .agents/skills/profit-engine/SKILL.md','status':'failed','exit_code':1}},
                  {'type':'turn.completed'})
    trace=parse_events(stream,'case','model','runtime',{'status':'blocked','findings':[]})
    assert trace['selected_skills']==[]
    assert trace['tool_calls'][0]['status']=='error'


@pytest.mark.parametrize('stream',[events({'type':'turn.completed'}),events({'type':'thread.started','thread_id':'id'}),
                                  events({'type':'thread.started','thread_id':'id'},{'type':'turn.failed'})])
def test_missing_or_failed_runtime_cannot_be_a_completed_evaluation(stream):
    with pytest.raises(ValueError):parse_events(stream,'case','model','runtime',{'status':'complete','findings':[]})


def test_unsupported_capabilities_fail_before_starting_a_model(tmp_path):
    request={'schema_version':'aria.agent-request.v1','capabilities':{'tools':['read_file'],'network':False}}
    with pytest.raises(ValueError,match='supports offline'):
        run(request,'nonexistent-binary','model',1)
