# Art direction: research review

Same facts, different jobs. Pick the layout for what the user is doing, not
for their industry label. Keep user brand tokens and component conventions
unless the user chooses a change. Use the preview's Direction selector on
the same data before choosing. Sample values are examples, not defaults.

| | Institutional terminal | Editorial brief |
| --- | --- | --- |
| Use for | Daily review, triaging many claims, opening evidence repeatedly | Reading a conclusion, handoff, screen or print |
| First visual priority | The discrepancy, units and shortcut to evidence | The main finding and why it can or cannot be supported |
| Layout | Compact counts, aligned values, consistent row rhythm; stack labels and values on narrow screens | One reading column, shorter measure, numbered sections, evidence directly below each claim |
| Typography | Sans-serif UI, tabular numerals, labels subdued but readable | Serif display in the example, neutral sans for metadata; keep user type choices if present |
| Color | Use emphasis on discrepancies and focus, not decoration; text describes every status | Paper-like surface, rules instead of cards; reserve accent for links and semantic states |
| Avoid | Three hero cards pushing the highest-priority work below the fold | A dense interactive queue in a handoff memo, and hidden notes in print |

## Design review

- Keep claim labels, reported/source values, units, evidence, and status
  identical when comparing directions. Use one data fixture, including a
  confirmed discrepancy, a missing source and long labels. A missing source
  must never read as a discrepancy or an approved result.
- Keep comparison labels visibly attached to each value. Distinguish
  a source name or filing location from the analyst’s evidence note; leave
  unknown metadata absent, and keep the original-source link visible when
  one was supplied.
- Decide what the first screen asks the user to do. Inspect evidence in a
  terminal; read it inline in a brief. If the design needs more decoration
  to tell the user what matters, fix hierarchy and reading order first.
- Check light/dark, keyboard navigation, narrow and wide layouts, long
  content, and empty/error/no-access states. No cropping of status, value
  or unit; do not encode outcome by hue alone. Compare actual renderings.
  In print, hide preview controls and include the evidence and status text.
- Accessibility and missing information are failures, not taste choices.
  For direction, typography and density, show both treatments and explain
  the tradeoff. Keep the chosen direction scoped to the user's project.
