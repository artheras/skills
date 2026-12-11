# The project owns its style

**Do not use a skill author's brand, a reference site, the type of product, or a different project's memory as the user's visual direction.** A finance product can be warm; a developer portfolio does not have to look like a terminal.

Before producing A/B images, record a short, active contract for the current project:

| Source | How to use it |
|---|---|
| Current user's explicit request or correction | Required and rejected traits; apply to every variant for this project. |
| Existing, verified target brand | Preserve unchanged traits unless the user explicitly overrides them. Don’t infer brand baggage from the user's other work. |
| Reference site | Describe the trait and ask/by context establish which part to borrow. A URL alone adopts no palette, effects, branding, or copy. When explicitly selected by the user, record the selected trait as a user direction and keep the reference link as evidence separately. |
| Library template, industry convention, style inference | Ideas only, not requirements and never transitive across projects. If still unknown, distinguish proposals from preferences or ask one focused question when the decision materially changes the design. |

Record the user's language and interpretation together. Example: “pure black page background” → require background `#000000`. Do not normalize “dark” to black. “Not a terminal” → avoid `terminal` visual language. Operationalize this visually: no diagnostic framing, log-style copy, pervasive monospace, or numbered chrome unless the user explicitly asks for a particular element. Keep a project-specific active record; retire superseded instructions rather than assuming list order means approval.

- Run `design_packs.py website-style < style-contract.example.json` to see a rejected sample. The command is read-only and ignores other-project defaults, templates and unselected references. Contradictory same-priority requirements are blockers, not creative choices. A current user rule overrides verified brand on that trait only.
- Evaluate each preview using actual rendered evidence. For background, sample the primary page shell and its visible overlays; record a standalone hex value only if it really is solid. Don't pass a dark-blue field as black, or use a tiny black region as evidence for a whole screen. For visual language, record observed characteristics and classify against the explicit rejection; if not inspected, leave it unknown. A match is only a comparison of reported observations, never independent visual verification, design approval or permission to write.
- With any unresolved conflict, unknown required trait, or mismatch, revise the concept before requesting approval. User corrections affect **all** variants for this project. They do not affect anyone else's website. Bind the plan's `style_contract_sha256` into the metadata of the rendered version before asking for approval; when the contract changes, the review ID changes too.

The sample deliberately fails two checks: the background is deep blue instead of pure black, and the rejected terminal visual language is present. It is a regression example, not a universal rule that sites must use black.
