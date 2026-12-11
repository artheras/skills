# From a brief to comparable product previews

From the Skills checkout, install to the target project's `.aria/skills` with `python scripts/install_skill.py ui-design-packs --target aria --dest /path/to/project/.aria/skills`. Open Aria Code in that project and run `/skills` to verify discovery. The release smoke checks discovery, not inference. Ask the coding agent: “Build a local FY2026 claims review page. One analyst should be able to find the gross-margin mismatch, then open its source. Show me an operations page and an editorial briefing using the same evidence. Don’t edit my project.”

Run `aria-skills run ui-design-packs design_packs.py -- study --brief "Review FY2026 gross-margin claims"`. The resolver returns the original brief, two visual directions, a mixed direction, and the fixed synthetic preview. It is not a language model and does not generate arbitrary sites or write to a project. A coding agent can use the same contract as a starting point when it adapts to a real project.

- A: compact operations page, claims register before the secondary finding on mobile, letting an analyst find a specific exception.
- B: editorial briefing, key finding first, then the same navigable register and source.
- C: the workbench header with B's finding-first flow. Theme and information order are separate choices; no copied evidence.
- Primary task in each direction: open the flagged claim and open the synthetic source excerpt, then identify the direction, magnitude, period, and source. No app changes, real finance data, network, or publishing.

## Human test protocol (not yet run)

Ask two people who did not write the brief to try both A and B; alternate which they see first. After five seconds, hide the screen and ask what the page does. Show it again and give 30 seconds to find the period, source location, and +4.2 percentage-point mismatch. Record completion, time, and mistakes separately; never report browser timings as human performance. Avoid coaching, and have participants say which layout fits which user.
