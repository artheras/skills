# Pick the material that fits the work

Read the relevant conversation and existing project before looking at the catalog. Write a private one-line design brief: **who needs to do what, with what real content, and what must not change**. If a personal experience or R&D decision matters, connect it to the visitor action using the [context brief](website-flow/context-brief.md). The agent interprets the conversation; this resolver receives a curated brief and never reads chats, guesses an aesthetic, or generates a design.

Choose up to four specific jobs, in visitor order. Do not add jobs just because assets exist. Examples: `show-project-proof`, `explain-product`, `read-a-report`, `find-and-open-results`, `review-before-submit`, `track-progress`, `save-a-form`, `show-feedback`, `explain-empty-search`, `show-an-object`, `explain-object-assembly`. Catalog options are candidate design parts, not obligations. If there is no match, use the project's own components or design a small original asset. Do not replace an actual product screenshot or a user's artwork with a generic Skill illustration.

Run `aria-skills run ui-design-packs design_packs.py -- materials-for-project < project.json`:

```json
{
  "project": "kiln-portfolio",
  "surface": "web",
  "directions": [
    {"project":"kiln-portfolio","origin":"user","trait":"background","value":"#000000","rule":"require"},
    {"project":"kiln-portfolio","origin":"user","trait":"aesthetic","value":"terminal","rule":"avoid"}
  ],
  "jobs": ["show-project-proof"],
  "capabilities": ["interactive-web"],
  "exclude_resources": ["product-launch"]
}
```

- Record the actual target: `web`, `ios`, `desktop-native`, or `html-report`. Capabilities are available for this project, not assumptions about the assistant. For a text-only host leave them empty; it can recommend a direction but not claim it rendered a preview. Only enable `motion`, `video`, `webgl` where appropriate; motion is always optional and needs reduced-motion testing.
- Use project-specific rules from the style contract. Change typography, spacing, hierarchy and tokens in the user's project; do not copy a pack's theme into it. A rejected named pack or component belongs in `exclude_resources`; rejected design traits go in `directions` and must still be checked in the actual preview. The resolver does not inspect CSS or visuals. In an unresolved style conflict, don't shortlist against the wrong assumptions.
- Show which material helps which specific action and what you decided not to use. Open licensed local files when accessible. Web source is not native source; a native host can borrow behavior and use native components. Keep stills or descriptive content when a video or 3D effect is optional. Never let decorative motion stand in for project proof.
- Compose with the user's real content and data only within the authorized scope. Check the key interaction, narrow view, keyboard, and any reduced-motion alternative. No shortlist approves implementation or publication.

If an existing project component and the bundled catalog both leave a real gap, consult the [optional read-only external sources](external-materials.md) for the same job. Preserve the user's approved design constraints even when using an external component.

The black example is only its project's input. For a white inventory app, a different project ID and a `#ffffff` rule with `find-and-open-results` and `review-before-submit` lead to different materials and no portfolio styling.
