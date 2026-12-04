# Local deployment and project reuse

Aria Skills is a portable skill catalog. Users can install its instructions and
resources in a local agent; Aria projects can load the same catalog and execute
the same bundled helpers. Neither path requires an Aria account, private backend,
Google Cloud project, hosted API, or a running server.

A complete skill workflow runs in the chosen agent host. The Python SDK exposes
instructions, declared capabilities and deterministic helpers; it does not
replace an agent, supply missing connectors, or turn every skill into an API.
Aria's hosting, scheduling, tenant management and cloud storage are separate
application services. Cloud deployment is optional for the skill catalog.

## Install locally

Use Python 3.10+ in your own virtual environment:

```sh
git clone https://github.com/artheras/skills aria-skills
cd aria-skills
python -m pip install .
aria-skills doctor
aria-skills list
```

The distribution includes all 38 skill directories, their reference files,
scripts and integrity lock. After installation the original checkout is not
needed. The package has no mandatory third-party runtime dependencies. For the
numerical research helpers install the optional analysis dependencies:

```sh
python -m pip install '.[analysis]'
```

Installation may download Python dependencies. Loading the catalog and running
supplied-data helpers do not require network access. Helpers that collect live
data or generate media still need their documented connectors and credentials.
`doctor` checks content integrity; it does not certify dependencies, sandboxing,
provider connectivity, or model behavior.

## Use in a local agent

Install a selected skill, or the whole catalog, using the same installer as the
source checkout:

```sh
aria-skills install profit-engine --target codex
aria-skills install --all --target claude --dry-run
aria-skills install --all --dest /path/to/project/.agents/skills
```

Targets are `claude`, `codex`, `cursor` and `aria`; the Aria target uses
`ARIA_SKILLS_PATH`. Existing skill directories are preserved unless `--force`
is supplied; replacements retain backups. Installation does not grant tool
permissions or connect an account. Hosts can load `SKILL.md` directly, map the
skill's declared capabilities to their own tools, and apply their own permissions.
Aria Code's existing native catalog loader continues to work unchanged.

## Execute a bundled helper

The CLI exposes the helper's own arguments and returns its actual exit status:

```sh
aria-skills show profit-engine
aria-skills run profit-engine profit_waterfall.py -- --demo
aria-skills run --cwd /path/to/data profit-engine profit_waterfall.py -- orders.json
```

The working directory controls relative data/output paths. Helpers are resolved
from the verified installed skill, independently of the current directory.
Use `aria-skills list` to discover helper filenames and `-- --help` to inspect
the selected helper. Reference-only skills have no executable helper.

Invoking `run` is an explicit request to execute local Python code. The host must
obtain any required command approval and enforce network/filesystem permissions.
The SDK checks hashes, declared execution policy and helper paths; it is **not a
sandbox**. Nonzero exit statuses and timeouts remain failures. Some helpers
produce an incomplete report with exit 0; inspect their documented data status.

## Use directly from an Aria project

Install a built wheel, or this checkout, into the project's environment:

```sh
python -m pip install /path/to/aria-skills
```

```python
import json
from aria_skills import Catalog

catalog = Catalog()                    # Installed, bundled catalog
skill = catalog.get('profit-engine')  # Hash verification before loading
description = skill.description      # Discovery metadata for skill selection
instructions = skill.instructions()  # Give to the project's agent when selected
policy = skill.policy()              # Map tools/permissions in the host

# Execute only after the host has authorized this bundled helper.
result = skill.run('profit_waterfall.py', ['orders.json'],
                   approved=True, cwd='/path/to/data', timeout=30)
result.check_returncode()
report = json.loads(result.stdout)    # This particular helper emits JSON
```

`Catalog('/path/to/aria-skills')` selects an explicit catalog checkout; the
`ARIA_SKILLS_ROOT` environment variable provides the same repository-root
configuration. Both override the bundled catalog and require its integrity lock.
`ARIA_SKILLS_PATH` remains the native agent loader/installer's skills-directory
setting; it is not interchangeable with the SDK's repository-root setting.

No new server or network hop is needed for this interface. Keep business
credentials and tenant authorization in the calling application. Supply real
inputs instead of routing production requests through `--demo`. For reproducible
integration, pin the wheel/version or an exact repository commit in the project
lockfile; content hashes detect changes but do not establish publisher identity.

## Build for distribution

```sh
python -m pip wheel . --no-deps --wheel-dir dist
# Install the built wheel on another machine, without the source checkout:
python -m pip install /path/to/aria_skills-0.11.0-py3-none-any.whl
```

This repository does not assume a PyPI publication. Build from this checkout or a
pinned public Git revision. A wheel contains the canonical skills once; external
users and Aria projects consume the same resources and calculation scripts.
