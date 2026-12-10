# Change & Evidence

Use this where people should inspect a real change and see which checks ran before a handoff, not as a generic success badge. Load `evidence.css` and `evidence.js`, then call `AriaChangeEvidence.render(root, model)`.

- Use `{state: "ready", revision, changes, checks}`. A change is `{title, before, after}`; render excerpts as plain text. A check is `{title, status, source, detail}` for a specific revision and attempt. Include the duration/record location in source when useful, but do not pass raw secrets or private logs. The component does not authenticate or execute a supplied check.
- Supply `passed` or `failed` only with a nonblank source. If none is supplied, the widget says “No evidence”. Keep “Not run” distinct from both. A produced result never implies it was checked.
- Render another state (such as `{state: "unavailable"}`) when the current project or permission changes and old evidence must disappear. Own revision matching, permissions, access checks, and approval in the host.
- Map the scoped `--evidence-*` tokens onto the host visual system. Keep status text visible independently of color; comparison stacks on narrow screens. For a user-initiated screen change, focus the heading returned by `render`.
- The standalone widget has no executable dependencies. The **preview** composes Task Progress and Decision Review from this same catalog; synthetic retry and handoff do not run a task, read a repo, or write any data. Do not copy the fixture into production records.

Run `AriaChangeEvidence.validate(model)` to get field paths before integration. Structural errors clear the display; missing pass/fail sources are downgraded to “No evidence” for the affected check only. Reference the catalog’s `contracts.d.ts` in TypeScript without adding runtime dependencies.
