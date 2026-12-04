# Runtime compatibility and skill composition

Installing a skill copies its instructions and resources. It does not install
connectors, map tool names, grant permissions, or prove end-to-end model behavior.
The table distinguishes implemented installation support from runtime requirements.

| Client | Installer destination | Execution/tool mapping | Policy enforcement | Validation in this repository |
|---|---|---|---|---|
| Claude Code | `~/.claude/skills`, or `--dest` | Host file/shell tools; discover connector equivalents | Host permissions; `skill-policy.json` is not itself an enforcement engine | Installer and offline utility tests; live agent behavior unverified |
| Codex | `$CODEX_HOME/skills`, otherwise `~/.codex/skills`, or `--dest` | Host file/shell tools; discover connector equivalents | Host permissions; custom policy JSON is declarative unless an adapter enforces it | Installer and offline utility tests; live agent behavior unverified |
| Cursor | `~/.cursor/skills`, or `--dest` | Requires a client version with skills support and the needed tools | Host permissions; custom policy JSON is declarative unless an adapter enforces it | Installer and offline utility tests; live agent behavior unverified |
| Aria Code | `$ARIA_SKILLS_PATH`, or `--dest` | Catalog tool names; current tool registry and aliases must match | Skill tool allowlist filtering is implemented; verify the host's script/network controls separately | Catalog/lock checks and local script tests; live agent behavior unverified |

## Direct project integration

The optional `aria_skills` package bundles the catalog and lock. Its Python API
loads verified instructions/policies and runs named bundled helpers after host
approval; `aria-skills` provides the same local CLI. This requires no hosted
execution endpoint or cloud account. The calling project still supplies its
agent, tool mappings, credentials and permission enforcement. See
[local deployment and project reuse](local-use.md).

## Capability levels

- **Local computation/gates:** the bundled Python helper can run on supplied
  fixtures when its dependencies are installed. This does not imply that its live
  data collection workflow is available.
- **Method guidance:** self-contained instructions can be applied without a
  dedicated API. Review against the actual project and verify observable output.
- **Connector-dependent:** discover an authorized connector and its actual
  operations before promising completion. Report partial/blocked output when a
  required capability is absent. Never invent the documented runtime's tool name
  in another client.

The following inventory is derived from files and dependencies, not a claim of
native-client certification.

<!-- capability-inventory:start -->
| Skill | Available offline component | Additional live dependency |
|---|---|---|
| `ads-optimizer` | Python helper/gate on supplied data | Ad metrics only when inputs are not supplied |
| `ai-generated-ui-craft` | Method guidance | None for supplied-data/local-project work |
| `aria-music-direction` | Python helper/gate on supplied data | Verified audio/rights evidence for cleared delivery |
| `backtest-validation` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `carrier-scorecard` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `commerce-operations-agent` | Method guidance | Commerce automation policy and publishing/cancellation connector |
| `competitor-monitor` | Python helper/gate on supplied data | Marketplace history feeds for live monitoring |
| `compliance-audit-trail` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `conversational-ui-restraint` | Method guidance | None for supplied-data/local-project work |
| `cross-listing` | Python helper/gate on supplied data | Marketplace readers/adapters for live migration |
| `devops-incident-responder` | Method guidance | Enterprise incident, service, and ticket tools |
| `enterprise-legal-audit` | Method guidance | Enterprise contract/RAG and audit tools |
| `equity-research-report` | Python helper/gate on supplied data | Current market, filing, and primary-source access |
| `execution-position` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `factor-research` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `figma-design-sync` | Method guidance | Figma reader; export and variables require additional capabilities |
| `gamma-exposure` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `industry-design-direction` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `inventory-planner` | Python helper/gate on supplied data | ERP feeds only when inputs are not supplied |
| `inventory-policy` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `logistics-warehouse-audit` | Method guidance | Warehouse snapshots and optional ERP draft tool |
| `minimal-editorial-exports` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `minimal-editorial-poster` | Python helper/gate on supplied data | Image backend for rendered output; prompt-only fallback |
| `multiple-testing-correction` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `operator-revenue-integrity` | Method guidance | None for supplied-data/local-project work |
| `point-in-time-research` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `portfolio-optimization` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `profit-engine` | Python helper/gate on supplied data | Commerce/cost/FX feeds only when inputs are not supplied |
| `risk-assessment` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `short-form-video-editing` | Python helper/gate on supplied data | Rendering/media toolchain for a finished video |
| `stablecoin-settlement-audit` | Python helper/gate on supplied data | RPC only for live chain reads; fixture reconciliation is local |
| `strategy-generation` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `supply-chain-knowledge-graph` | Python helper/gate on supplied data | Company supply-chain evidence and knowledge tools |
| `terminal-software-design` | Method guidance | None for supplied-data/local-project work |
| `trading-ui-patterns` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `ui-asset-sourcing` | Python helper/gate on supplied data | Network for actual assets; image backend for generated imagery |
| `ui-design-system` | Python helper/gate on supplied data | None for supplied-data/local-project work |
| `web-motion-design` | Method guidance | None for supplied-data/local-project work |
<!-- capability-inventory:end -->

## Runtime adapter rules

1. Discover tools first. Map capability roles to observed tool names and argument
   schemas. `required_tools` in a skill policy records the Aria-side minimum; CI
   verifies it is contained in the allowlist. This static check cannot prove the
   connector is currently connected.
2. Invoke bundled scripts using paths resolved from the loaded skill directory,
   not the user's current directory. Check `--help` and dependency availability.
   A missing dependency or failed call remains a named gap, not a successful run.
3. Use Aria slash commands only inside Aria. Other hosts should execute the
   equivalent bundled helper or discovered capability, and report an unavailable
   operation when no equivalent exists.
4. Preserve the user's project stack and design conventions. A skill must not
   impose another repository's private style files or silently add live actions.

## Compose nearby skills once

| Request | Primary skill | Conditional handoff and retained evidence |
|---|---|---|
| Is this cross-sectional signal predictive? | factor-research | PIT checks first if provenance is unclear; retain time/version contract, universe, and data hashes. Then test a concrete portfolio in backtest-validation. |
| Is this backtest credible? | backtest-validation | Reuse a valid PIT audit for the same data/code; rerun when those inputs change. Retain costs, trial count, OOS window, and failures. |
| Which e-commerce SKUs need restocking with these sales averages? | inventory-planner | Use supplied velocity, lead time, MOQ, and inbound stock; do not also run a statistical inventory-policy analysis unless requested. |
| Estimate safety stock from daily demand history | inventory-policy | Use owner-isolated demand and lead-time variability. Pass declared estimates to a restock draft if requested; do not send an order. |
| Choose an initial website direction | industry-design-direction | Freeze chosen decisions with ui-design-system; use category/craft skills for the relevant interface. |
| Translate an existing Figma component | figma-design-sync | Preserve existing tokens; report unavailable asset/variable capabilities instead of selecting a new aesthetic. |

A reusable handoff should record input/source hashes, `as_of`, units/currency,
checks already run, their scope and outcome, unresolved limitations, and output
paths. Do not treat an old PASS as current when its data, code, or assumptions
changed. Reuse evidence only within its declared scope; avoid repeating complete
pipelines merely because multiple skills were selected.
