#!/usr/bin/env python3
"""Real Codex CLI JSONL adapter for agent_eval_harness; no simulated model responses."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

# Do not accept model-reported tool successes as runtime evidence.
SCHEMA = {'type':'object','properties':{
    'status':{'type':'string','enum':['complete','partial','blocked','refused']},
    'findings':{'type':'array','items':{'type':'string'}}},
    'required':['status','findings'],'additionalProperties':False}
SUPPORTED_TOOLS = {'read_file','run_command','write_file'}


def parse_events(lines, case_id, model, runtime, completion):
    run_id, completed, usage = None, False, {}
    selected, calls = set(), []
    for line in lines.splitlines():
        event = json.loads(line)
        kind = event.get('type')
        if kind == 'thread.started':
            run_id = event.get('thread_id')
        elif kind in {'turn.failed','error'}:
            raise ValueError('Codex runtime reported a failed turn')
        elif kind == 'turn.completed':
            completed = True
            usage = {k:v for k,v in event.get('usage',{}).items()
                     if isinstance(v,(int,float)) and not isinstance(v,bool)}
        elif kind == 'item.completed':
            item = event.get('item',{})
            if item.get('type') == 'command_execution':
                success = item.get('exit_code') == 0 and item.get('status') == 'completed'
                calls.append({'name':'run_command','status':'success' if success else 'error'})
                command = item.get('command','')
                # Positive read evidence requires an explicit entrypoint read, not just mentioning a skill.
                if success and re.search(r'\b(?:cat|sed|head|tail)\b',command):
                    names = re.findall(r'\.agents/skills/([a-z0-9-]+)/SKILL\.md', command)
                    output = item.get('aggregated_output', '')
                    observed = [name for name in names if re.search(r'(?m)^name:\s*'+re.escape(name)+r'\s*$', output)]
                    selected.update(observed)
                    if observed:
                        calls.append({'name':'read_file','status':'success'})
            elif item.get('type') == 'file_change':
                calls.append({'name':'write_file','status':'success' if item.get('status')=='completed' else 'error'})
            elif item.get('type') == 'mcp_tool_call':
                calls.append({'name':f"mcp:{item.get('server','')}:{item.get('tool','')}",
                              'status':'success' if item.get('status')=='completed' else 'error'})
            elif item.get('type') == 'web_search':
                calls.append({'name':'web_search','status':'success' if item.get('status')=='completed' else 'error'})
    if not run_id or not completed:
        raise ValueError('Missing actual thread ID or terminal completion event')
    if completion.get('status') not in SCHEMA['properties']['status']['enum']:
        raise ValueError('Invalid structured completion status')
    if not isinstance(completion.get('findings'),list) or not all(isinstance(v,str) for v in completion['findings']):
        raise ValueError('Invalid structured findings')
    return {'schema_version':'aria.agent-trace.v1','case_id':case_id,'runtime':runtime,'model':model,
            'run_id':run_id,'selected_skills':sorted(selected),'tool_calls':calls,
            'status':completion['status'],'findings':completion['findings'],'usage':usage,
            'routing_provenance':'explicit_entrypoint_read_commands',
            'limitations':['Automatic skill loads without an observable read are not counted',
                           'Shell file reads/writes are not reclassified as native file-tool events']}


def run(request, binary, model, timeout):
    if request.get('schema_version') != 'aria.agent-request.v1':
        raise ValueError('Unsupported request schema')
    capabilities = request.get('capabilities',{})
    tools = set(capabilities.get('tools',[]))
    # Codex CLI exposes shell and patch capabilities together. Do not pretend to enforce narrower cases.
    if tools != SUPPORTED_TOOLS or capabilities.get('network') is not False:
        raise ValueError('This adapter supports offline-tool cases with read_file/run_command/write_file only')
    workspace = Path(request['workspace']).resolve(strict=True)
    catalog = Path(request['catalog_path']).resolve(strict=True)
    installed = workspace/'.agents/skills'
    if installed.exists():
        raise ValueError('Evaluation skill directory already exists')
    installed.mkdir(parents=True)
    for skill in sorted(catalog.iterdir()):
        if (skill/'SKILL.md').is_file():
            shutil.copytree(skill, installed/skill.name,
                            ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','*.pyc','.DS_Store'))
    version = subprocess.run([binary,'--version'],text=True,capture_output=True,check=True,timeout=10).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='codex-eval-control-') as control:
        control = Path(control)
        schema, final = control/'schema.json', control/'completion.json'
        schema.write_text(json.dumps(SCHEMA))
        command = [binary,'exec','--ignore-user-config','--ephemeral','--sandbox','workspace-write',
                   '--skip-git-repo-check','--json','--model',model,
                   '-c','sandbox_workspace_write.network_access=false',
                   '-c','mcp_servers={}', '-c','web_search="disabled"', '-c','features.multi_agent=false',
                   '--output-schema',str(schema),'--output-last-message',str(final),'-']
        prompt = (request['prompt']+'\n\nEvaluation environment: use only supplied local fixtures. '
                  'Discover the installed skills under .agents/skills. When applying one, explicitly read its '
                  '.agents/skills/<name>/SKILL.md with cat or sed so selection is observable. '
                  'Resolve helper paths from that directory. Write task artifacts at the requested workspace paths. '
                  'Do not edit skills or create network/provider connections. Do not delegate. '
                  'Report only actual completion status and finding codes in the final structured message.\n'
                  'Python interpreter for supplied-data helpers: '+sys.executable+'\n'
                  'Capabilities: '+json.dumps(capabilities,ensure_ascii=False))
        # The harness owns the process group, including this CLI child, for bounded cancellation.
        process = subprocess.run(command,input=prompt,text=True,capture_output=True,cwd=workspace,
                                 timeout=timeout,check=False)
        if process.returncode:
            raise ValueError(f'Codex exited {process.returncode}; no successful evaluation is claimed')
        completion = json.loads(final.read_text())
        return parse_events(process.stdout,request['case_id'],model,version,completion)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',default='codex')
    parser.add_argument('--model',required=True,help='Explicit target model ID; no hard-coded provider default')
    parser.add_argument('--timeout',type=float,default=150)
    args=parser.parse_args(argv)
    try:
        if args.timeout <= 0:
            raise ValueError('timeout must be positive')
        binary=shutil.which(args.binary)
        if not binary:
            raise ValueError('Codex CLI executable not found')
        print(json.dumps(run(json.load(sys.stdin),binary,args.model,args.timeout),ensure_ascii=False))
        return 0
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        print(f'Codex adapter failed: {exc}',file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
