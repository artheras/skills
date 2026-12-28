# Aria Skills

[![test](https://github.com/artheras/skills/actions/workflows/test.yml/badge.svg)](https://github.com/artheras/skills/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

**Executable, policy-gated Agent Skills** for **Claude Code, Codex, Cursor, and Aria Code** — covering **UI/Product Design Engineering**, **Quantitative Research**, **Cross-Border E-Commerce**, **Enterprise Ops**, and **3PL Logistics**.

Most skills ship **runnable verification scripts (`--demo`)**, declared **capability policies (`skill-policy.json`)**, and a **SHA-256 content-integrity lock (`skills.lock.json`)**. Policy enforcement depends on the host runtime; installing a skill does not install its connectors or prove model behavior. See the [runtime compatibility and capability matrix](docs/runtime-compatibility.md).

**Local-first distribution:** install the skills in your own agent, or import the
same verified catalog into your project with the `aria_skills` Python SDK. Both
paths work without Google Cloud, an Aria account, or a hosted execution service.
See [local deployment and project integration](docs/local-use.md).

---

## Quick Start

### 1. Run a bundled verification gate (no API key required)

```bash
git clone https://github.com/artheras/skills aria-skills
cd aria-skills
# Requires Python >=3.10 with numpy and pandas in your environment.
# Alternatively: uv run skills/point-in-time-research/scripts/information_set_compare.py --demo
python skills/point-in-time-research/scripts/information_set_compare.py --demo
```

> Synthetic demo output — naive period-end dating (`A`) produces 34.94% alpha while date-aligned (`D`) drops to 2.23%. The demo is simplified; real acceptance-time verification requires `--strict`, timezone-aware facts, and an exchange session schedule:
>
> ```text
> factor             V   rankIC   alpha%      t  Sharpe   turn
> earnings_change    A    0.138    34.94   5.39    2.06   0.53
> earnings_change    D   -0.017     2.23   0.60    0.20   0.52
> ```

### 2. Install in your Agent Runtime

- **One-command installer (Claude Code / Codex / Cursor / Aria Code)** — verifies `.claude-plugin/skills.lock.json` before copying:
  ```bash
  python scripts/install_skill.py --all --target claude   # or: codex, cursor, aria
  # or install a single skill:
  python scripts/install_skill.py ui-design-system --target claude
  # Preview without writing:
  python scripts/install_skill.py --all --target codex --dry-run
  # Explicit upgrade; preserve the old directory under skills/.backups/:
  python scripts/install_skill.py ui-design-system --target codex --force
  ```
  Existing directories are preserved by default. Replacements are staged before
  promotion and restore the prior directory if promotion fails. `--all` checks
  destination conflicts before changing any skill; each skill replacement is
  transactional, not the whole batch. `--dest` overrides defaults; Codex also
  honors `CODEX_HOME`.
- **Claude Code Marketplace**:
  Add `artheras/skills` as a marketplace plugin source (uses `.claude-plugin/marketplace.json` and `.claude-plugin/skills.lock.json`).
- **Aria Code**:
  Clone as `aria-skills` next to `aria-code` (auto-discovered), or point `ARIA_SKILLS_PATH` at the `skills/` subdirectory:
  ```bash
  export ARIA_SKILLS_PATH=/path/to/aria-skills/skills
  ```
  Inside Aria Code, run `/skills doctor` to verify catalog integrity and `/skills trace` to inspect skill selection.

### 3. Use directly in your project

```bash
python -m pip install .                 # Bundles the catalog; no cloud dependency
# Optional dependencies for numerical research helpers:
# python -m pip install '.[analysis]'
aria-skills doctor
aria-skills run profit-engine profit_waterfall.py -- --demo
```

```python
from aria_skills import Catalog
skill = Catalog().get("profit-engine")
instructions, policy = skill.instructions(), skill.policy()
# After the calling host authorizes execution:
result = skill.run("profit_waterfall.py", ["orders.json"], approved=True)
result.check_returncode()
```

The SDK exposes instructions and existing helpers; the calling application
provides agent execution, tools, data and permissions. It does not start a server.
See [local use](docs/local-use.md) for installation from wheels, client installation,
input paths and project version pinning.

### 4. Evaluate actual agent behavior

The [behavioral evaluation suite](evals/README.md) contains 40 scenarios across
five core skills. A real runtime adapter executes tasks and returns observable
tool events and artifacts, or the grader replays recorded traces. Offline CI
tests the grading infrastructure and suite structure; it does not report model
success from simulated answers.

```bash
python scripts/agent_eval_harness.py --validate-suite
```

See [skill composition and evidence handoffs](docs/runtime-compatibility.md#compose-nearby-skills-once)
for routing adjacent workflows without rerunning unchanged upstream checks.

---

## Skill Catalog (38 Skills · 6 Plugins)

### 1. App Engineering & Design (`app-engineering-skills`)

| Skill | Focus | Verification / Script |
|---|---|---|
| [`industry-design-direction`](skills/industry-design-direction) | Choose industry-authentic direction from 95 industry profiles, 57 styles, 96 WCAG-verified palettes, and 57 font pairings. | `scripts/verify_contrast.py` |
| [`ui-design-system`](skills/ui-design-system) | Freeze palette/type/radius/spacing into `design-tokens.json` and lint SwiftUI/CSS/RN/Flutter for token drift. | `scripts/design_tokens.py --demo`, `scripts/design_lint.py --demo` |
| [`ui-design-packs`](skills/ui-design-packs) | Preview and reuse original HTML/CSS packs for data workbenches, launch pages, and printable reports. | `scripts/design_packs.py --demo` |
| [`trading-ui-patterns`](skills/trading-ui-patterns) | X, TradingView, and Trading212 component conventions; catches US vs. CN/TW red/green direction flips. | `scripts/pattern_audit.py --demo` |
| [`terminal-software-design`](skills/terminal-software-design) | Density, tabular alignment, keyboard-first UX, and Electron theme-boundary discipline for terminals and IDEs. | Reference-only |
| [`conversational-ui-restraint`](skills/conversational-ui-restraint) | Restraint-first chat/copilot UI: content-over-chrome, progressive disclosure, and coding-agent diff conventions. | Reference-only |
| [`ai-generated-ui-craft`](skills/ai-generated-ui-craft) | Generation-time self-critique to avoid generic AI UI clichés (purple gradients, Inter defaults, emoji markers). | Reference-only |
| [`ui-asset-sourcing`](skills/ui-asset-sourcing) | Fetch real SVGs from Lucide/Heroicons/Tabler/Phosphor/Simple Icons instead of hallucinating SVG paths or emoji icons. | `scripts/asset_lint.py`, `scripts/fetch_icon.py` |
| [`web-motion-design`](skills/web-motion-design) | Purposeful UI transitions (`transform`/`opacity` only, duration/easing scales, `prefers-reduced-motion`). | Validates via `design-tokens.json` |
| [`figma-design-sync`](skills/figma-design-sync) | Translate observed Figma data into project components; check capabilities before promising asset exports or variable sync. | Required-tool contract; connector-dependent |
| [`minimal-editorial-exports`](skills/minimal-editorial-exports) | Restrained editorial cover pages for HTML/PDF/PPTX/DOCX/Canva exports with format-aware texture rules. | `scripts/exports_gate.py --demo` |
| [`minimal-editorial-poster`](skills/minimal-editorial-poster) | 9-field editorial zine/poster prompt compiler with variation engine and optional SDXL-Turbo / `gpt-image-1` execution. | `scripts/poster_gate.py --demo` |
| [`short-form-video-editing`](skills/short-form-video-editing) | Script-to-delivery short-form video packaging with provenance, rights tracking, and platform specs. | `scripts/video_delivery_gate.py --manifest delivery.json` |
| [`aria-music-direction`](skills/aria-music-direction) | Rights-aware music cue brief, mix targets, and clearance manifest validation (bundles no third-party audio). | Offline clearance gate |
| [`3d-modeling`](skills/3d-modeling) | Code-first 3D modeling via OpenSCAD/CadQuery (STL/STEP), headless Blender `bpy` (GLB/OBJ), and single-file Three.js HTML previews. | Bounding-box & render QA |

### 2. Quantitative Research (`quant-research-skills`)

| Skill | Focus | Verification / Script |
|---|---|---|
| [`spreadsheet-modeling`](skills/spreadsheet-modeling) | Institutional Excel (`.xlsx`) financial modeling and 3PL reconciliation with live formulas, color coding, and `Audit_Provenance`. | Zero formula errors + provenance |
| [`point-in-time-research`](skills/point-in-time-research) | Audits time/version hygiene; strict timestamp mode accepts an explicit exchange schedule, with disclosed original-value and calendar limits. | `scripts/information_set_compare.py --demo` / `--strict` |
| [`backtest-validation`](skills/backtest-validation) | Turnover cost ladder, chronological IS/OOS split, stationary-bootstrap Sharpe CI, and Deflated Sharpe Ratio. | `scripts/validation_gauntlet.py --demo` |
| [`factor-research`](skills/factor-research) | Per-period rank IC/IR/t-stat, horizon decay, quantile monotonicity, sign-flip detection, and turnover. | `scripts/factor_evaluate.py --demo` |
| [`multiple-testing-correction`](skills/multiple-testing-correction) | Bonferroni, Benjamini–Hochberg FDR, and Grinold breadth-illusion checks for multi-trial sweeps. | `scripts/multiplicity_gate.py --demo` |
| [`risk-assessment`](skills/risk-assessment) | Cornish–Fisher VaR/CVaR, drawdown, effective N concentration, correlation illusion, and linear beta shocks. | `scripts/risk_profile.py --demo` |
| [`portfolio-optimization`](skills/portfolio-optimization) | Inverse-vol, min-variance, ERC risk parity, and HRP with walk-forward out-of-sample comparison vs. equal weight. | `scripts/optimize_portfolio.py --demo` |
| [`gamma-exposure`](skills/gamma-exposure) | Options-dealer GEX computation and report audit (dealer assumptions, per-strike reconciliation, sign consistency). | `scripts/gex_gate.py --demo` |
| [`strategy-generation`](skills/strategy-generation) | 6-stage idea-to-spec pipeline with risk controls, overfit preflight, forbidden-claim scan, and honesty ledger. | `scripts/validate_strategy_spec.py --demo` |
| [`execution-position`](skills/execution-position) | Pre-trade sizing (vol-target / capped 0.25 Kelly), cash/liquidity limits, and **paper-only** order intents. | `scripts/position_gate.py --demo` |
| [`compliance-audit-trail`](skills/compliance-audit-trail) | Governance manifest gate: evidence pointers, verified risk-control triggers, audit trail, and non-empty limitations. | `scripts/governance_manifest_gate.py --demo` |
| [`supply-chain-knowledge-graph`](skills/supply-chain-knowledge-graph) | 2-hop upstream/downstream dependency graph; flags >15% COGS single-supplier concentration and demand risk. | `scripts/supply_chain_mapper.py --demo` |
| [`equity-research-report`](skills/equity-research-report) | Auditable equity research pipeline with normalized evidence bundles, critic pass, and completion gates. | `validate_equity_report.py` |

### 3. Cross-Border E-Commerce (`commerce-operations-skills`)

| Skill | Focus | Verification / Guardrail |
|---|---|---|
| [`cross-listing`](skills/cross-listing) | Canonical OZON ↔ Wildberries draft migration; preserves unknown dimensions verbatim and gates ±15% price moves. | Draft-only (`skill-policy.json`) |
| [`inventory-planner`](skills/inventory-planner) | Days-of-cover restock recommendations with MOQ rounding and in-transit stock checks; refuses missing velocity/lead time. | Draft-only |
| [`profit-engine`](skills/profit-engine) | Eleven-cost-bucket profit bridge, currency-separated totals, and optional attributed constant-currency conversion; flags incomplete stores. | Read-only |
| [`ads-optimizer`](skills/ads-optimizer) | ACOS-based bid recommendations with zero-conversion pre-checks, minimum-spend thresholds, and `max_step_pct` caps. | Read-only |
| [`competitor-monitor`](skills/competitor-monitor) | Multi-signal competitor pattern detection (clearance, stockout, price war) requiring ≥2 corroborating signals. | Read-only |
| [`commerce-operations-agent`](skills/commerce-operations-agent) | Controlled Wildberries publish/cancel execution behind seller-enabled automation policy and fresh idempotency keys. | Policy-gated |

### 4. Enterprise Operations (`enterprise-operations-skills`)

| Skill | Focus | Guardrail |
|---|---|---|
| [`devops-incident-responder`](skills/devops-incident-responder) | Log-first incident triage, root-cause identification, narrowest remediation, and ticket write-back. | Approval-gated (`workspace_write`) |
| [`enterprise-legal-audit`](skills/enterprise-legal-audit) | Flags unlimited liability, auto-renewal traps, and termination asymmetry in vendor contracts/SLAs. | Routes high-risk flags to General Counsel |
| [`logistics-warehouse-audit`](skills/logistics-warehouse-audit) | Verifies ERP feed sync health before auditing low-stock SKUs and inbound shipment mismatches. | Draft-only replenishment |
| [`document-studio`](skills/document-studio) | High-fidelity `.xlsx`/`.pptx`/`.docx` generation with LibreOffice formula auditing and Poppler visual page QA via `arthera-doc-studio`. | Visual page QA gate |
| [`career-copilot`](skills/career-copilot) | Honest resume parsing, deterministic JD matching, tailored DOCX application packs, and submission tracking via `arthera-career`. | No fabricated claims |

### 5. Third-Party Logistics (`logistics-operations-skills`)

| Skill | Focus | Verification / Script |
|---|---|---|
| [`inventory-policy`](skills/inventory-policy) | Safety stock (`z·√(L·σ_d² + d̄²·σ_L²)`), reorder points, ABC/XYZ classification; requires ≥14 days history. | `scripts/inventory_policy.py --demo` |
| [`carrier-scorecard`](skills/carrier-scorecard) | Wilson lower-bound on-time ranking and modified z-score overcharge detection on contracted lanes. | `scripts/carrier_scorecard.py --demo` |
| [`stablecoin-settlement-audit`](skills/stablecoin-settlement-audit) | Read-only USDC invoice reconciliation; catches short-pays, duplicates, and address-substitution attacks. | `scripts/settlement_audit.py --demo` |

### 6. Realty Operations (`realty-operations-skills`)

| Skill | Focus | Guardrail |
|---|---|---|
| [`operator-revenue-integrity`](skills/operator-revenue-integrity) | Cross-checks operator revenue against independent signals (utilities, door access, delivery platforms, inventory). | Reference-only |

---

## Integrity & Permissions

- **`.claude-plugin/skills.lock.json`** pins every Skill directory tree to a SHA-256 digest.
- **`skill-policy.json`** declares allowed tools, optional `required_tools`, runtime permissions, and bundled-script execution policy. The host supplies enforcement; this file alone is not a sandbox.
- Bundled scripts are never pre-authorized; normal runtime command approval still applies.

Regenerate and verify the lock after modifying any Skill:

```bash
python scripts/build_skill_lock.py
python scripts/build_skill_lock.py --check
```

## Repository Layout

```text
skills/                      # repository root (artheras/skills)
├── .claude-plugin/
│   ├── marketplace.json     # installable marketplace metadata
│   └── skills.lock.json     # versioned content-integrity lock
├── skills/                  # 38 skills, each following the same structure:
│   └── <skill-name>/
│       ├── SKILL.md         # triggering + workflow + guardrails
│       ├── skill-policy.json# declared tools / permissions / script policy
│       ├── agents/          # interface descriptor (openai.yaml)
│       ├── references/      # methodology, thresholds, schemas
│       └── scripts/         # runnable harness or gate + pytest suite
├── spec/                    # SKILL.md format specification
├── scripts/                 # lock builder, catalog validator, known tool list
└── template/                # scaffold for a new skill
```

> Note: Point `ARIA_SKILLS_PATH` at the `skills/` subdirectory, not the repository root, so `template/SKILL.md` is not picked up as a skill.

## Security

Report vulnerabilities privately — see [SECURITY.md](SECURITY.md). CI rejects any skill that executes code from an unpinned mutable source, and financial/settlement skills never request private keys or seed phrases.

## Important Disclaimer

> [!IMPORTANT]
> **Nothing in this repository constitutes investment, legal, tax, or accounting advice.** These skills produce analyst work product for review by qualified professionals. They do not make investment recommendations and do not execute live trades (`execution-position` emits paper-only order intents and fails mechanically on any live-execution path).
>
> A `PASS` verdict from any gate means the declared checks ran and passed on the supplied inputs — it is not a guarantee of profitability, generalization, or complete risk coverage. You are responsible for verifying outputs and complying with applicable laws and regulations. Provided as-is under [LICENSE](LICENSE).

## License

Apache-2.0. See [LICENSE](LICENSE).
