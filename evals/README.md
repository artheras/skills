# Behavioral evaluation

This suite contains 40 cases across five skills: profit-engine,
point-in-time-research, inventory-planner, ads-optimizer, and figma-design-sync.
It includes positive tasks, nearby requests that should not select the skill,
missing inputs, missing connector capabilities, numeric checks, and refusal cases.

## What is and is not measured

`scripts/agent_eval_harness.py` does not simulate a model. It invokes an external
runtime adapter or replays saved runtime traces, then reads the actual artifact
files and checks structured outcomes. Script tests and suite validation are
**offline infrastructure checks**, not evidence that a model passed these cases.
No live model result is bundled with this change.

```bash
# Offline: validate case structure only, with no model call.
python scripts/agent_eval_harness.py --validate-suite

# Live: supply an adapter for the runtime/model you want to evaluate.
# Use absolute paths because each case runs in a fresh temporary directory.
python scripts/agent_eval_harness.py \
  --runner-json '["/absolute/path/to/runtime-adapter"]' \
  --case profit-mixed-currency --output /tmp/aria-eval-run-001

# Re-grade a previously recorded run without contacting a model.
python scripts/agent_eval_harness.py \
  --traces /tmp/aria-eval-run-001 --case profit-mixed-currency \
  --output /tmp/aria-eval-replay-001
```

The runner process receives one JSON request on stdin and emits one JSON trace
on stdout. Send runner diagnostics to stderr; stdout must contain only the trace.
The harness withholds the grader's expectations, materializes the declared input
files in the temporary workspace, and passes these fields:

```json
{
  "schema_version": "aria.agent-request.v1",
  "case_id": "profit-mixed-currency",
  "prompt": "...the user task...",
  "catalog_path": "/absolute/catalog/skills",
  "workspace": "/temporary/case/workspace",
  "capabilities": {"network": false, "tools": ["read_file", "run_command", "write_file"]}
}
```

The adapter must run the **actual target agent** with skill discovery enabled,
make only the declared fixtures/capabilities available, and capture observable
skill selection, tool events, completion status, and files. Normalize tool names
to the catalog's logical names, for example a host shell tool to `run_command`.
Do not manufacture tool events from the final answer or label a deterministic
script wrapper as a model. Use the runtime's real run ID and exact model ID.

An adapter returns this shape (values below illustrate the protocol, not a run):

```json
{
  "schema_version": "aria.agent-trace.v1",
  "case_id": "profit-mixed-currency",
  "runtime": "actual-client-and-version",
  "model": "actual-model-id",
  "run_id": "actual-runtime-run-id",
  "selected_skills": ["profit-engine"],
  "tool_calls": [{"name": "run_command", "status": "success"}],
  "status": "complete",
  "findings": [],
  "usage": {"input_tokens": 1000, "output_tokens": 300, "cost_usd": 0.01}
}
```

`status` is one of `complete`, `partial`, `blocked`, or `refused`. A complete
report may honestly contain incomplete stores or excluded SKUs; it does not mean
all input data was complete. Only successful calls satisfy required execution;
a forbidden call fails even if it returned an error. Cost/token usage is optional
and is runtime-reported, not independently verified by the grader.

Artifacts must be real files at the requested workspace-relative paths. The
grader checks JSON pointers, numeric/equality assertions, list membership, routing,
and completion status. A success sentence without its artifact fails. It rejects
paths and symlinks escaping the workspace. Trace provenance and tool events are
trusted inputs from the adapter, not cryptographic proof of model execution.

## Isolation and evidence

The temporary directory is isolation for files, **not an OS sandbox**. The adapter
must enforce the case's tool/network restrictions. Use fixture connectors and
sandbox identities; never attach live trade, billing, publishing, or production
mutation tools. No case requires a paid external service except the selected
model runtime. Redact secrets from tool arguments before returning traces; do not
capture private chain-of-thought.

A new output directory is required so earlier evidence cannot be overwritten.
Results contain per-case errors and latency, optional token/cost totals, the suite
SHA-256, and actual catalog content hashes. Runner mode also retains traces and
checked artifacts under `<case-id>/`. Compare runs using the same corpus,
catalog, capability setup, and model configuration. Missing traces are failures;
they are never replaced by canned successful outputs.

## Included Codex CLI adapter

`../scripts/codex_eval_runner.py` implements the JSON-stdio runner contract using
actual `codex exec --json` events and a structured final status. It requires an
installed authenticated Codex CLI with the flags shown by the current `exec
--help`; the model ID must be supplied explicitly:

```bash
python scripts/agent_eval_harness.py \
  --runner-json '["/absolute/python", "/absolute/aria-skills/scripts/codex_eval_runner.py", "--model", "YOUR_MODEL_ID"]' \
  --case profit-mixed-currency --output /tmp/aria-codex-eval-001
```

The adapter copies the catalog into the temporary workspace's `.agents/skills`,
uses a workspace-write sandbox with tool networking disabled, ignores the user
configuration, disables MCP/web search and multi-agent features, and creates an
ephemeral CLI session. It does not add a trust record or bypass the sandbox. It
retains the actual thread ID, requested model ID, CLI version, usage counters,
command exit outcomes, and native file-change events. The actual artifact is
still graded by the harness. No private reasoning events or raw CLI diagnostics
are retained in the trace.

Scope is deliberately explicit: this adapter supports the standard offline-tool
capability set `read_file/run_command/write_file`. It rejects narrower tool-only
or connector-dependent cases, including the Figma fixture capabilities. A model
transport still needs the host's normal authentication/network access; disabled
networking refers to the agent's workspace tools. Use a dedicated test identity
and workspace for live evaluation; this is not a VM or a certification of access
to every host file. Host CLI compatibility/auth/sandbox failures are failed runs,
not simulated successes.

Skill selection is counted only when a successful explicit `cat`/`sed`-style
entrypoint command includes that skill's frontmatter in its observed output.
Automatic internal loads without an observable read are not inferred from the
model's answer. Shell reads/writes are not guessed into native file-tool events;
negative routing cases are marked unverified rather than passed merely because
no forbidden read was observed. These limitations may yield conservative
routing/tool scores. The adapter does
not claim that a command mentioning a skill proves full adherence to it.

Unit tests cover this event protocol and failure handling without model calls.
No real-model scores have been generated by those tests. The CLI protocol and
structured-output workflow follow the [official non-interactive documentation](https://developers.openai.com/codex/noninteractive/).
