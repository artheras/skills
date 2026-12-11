# Turn conversation into a design brief, not a biography dump

Before looking for visual references, read the relevant turns already available for **this** project. Do not pull unrelated conversations, cross-account history or private files; the host must explicitly supply any additional material. Keep three columns in working notes: what the user actually said and where, the design interpretation, and what is confirmed for this preview's audience. Record only needed excerpts locally, not in a repo, telemetry, or a third-party design tool.

1. **Extract choices, not adjectives.** Find a concrete experience, observation or constraint and a decision it may have led to: what was tried, why one option was chosen over another, and what can be shown. Prefer the latest explicit correction. A relationship between two facts is an interpretation until supported; don't turn chronology into causality or invent motivations, collaborators or results. Label any project evidence as idea, experiment, prototype, or shipped at the exact surface shown. A mock, test or release artifact proves only what it actually records.
2. **Give the visitor a way to discover that decision.** Draft one line privately: “Because of [experience or project constraint], [decision] changed [observable thing]. The visitor [action] and sees [artifact]; the same content is available through [direct route].” If changing the person or project leaves the experience identical, revise the content or mechanic. Typography, imagery and motion should support the discovery, not stand in for it. A plain diagram, excerpt, photograph, or reproducible comparison is often better than a generic animated timeline. A company site can lead with project constraints and avoid personal details entirely.
3. **Resolve only what changes direction.** Reuse facts the user has already approved for this concept and audience; mentioning a fact in chat, or its being publicly visible elsewhere, isn't permission to feature it. Omit sensitive or unrelated facts. With no approved anchor, continue with a neutral prototype; ask one focused question if the answer would change the concept: “Which real decision would you like visitors to discover, and is there an artifact from it we can show here?” Never make a user repeat details that are available and approved.

**Fictional examples (do not reuse as copy):**
- A personal site: a ceramicist describes glazes looking different after a shared kiln moved. A control compares two documented test tiles at the same angle, then reveals why a firing schedule changed. A plain comparison opens the same evidence. This tells a story about a design decision without narrating the person's whole life.
- A product concept: field testers had to continue in a dead zone. The designer built a prototype queue with visible pending and synced states. A short replay exposes that state transition; the same story is in a static two-frame comparison. Label it a prototype, not a shipped product or customer result.

## Local packet check

Run `design_packs.py website-context < context.json` with a curated packet, not the chat transcript. Use non-identifying IDs; keep the actual copy and provenance in your scoped working notes. This optional command can catch accidental scope/approval/stage mismatches before review. It cannot verify a conversation, causality, copy, consent or design quality. Review the actual visuals and captions with the user. A passing packet never authorizes implementation or publication.

```json
{
  "project_id": "tile-portfolio",
  "facts": [
    {"id":"kiln-move","project_id":"tile-portfolio","kind":"experience","source":"user-chat","stage":"not-applicable","confirmed":true,"show_in_preview":true,"sensitive":false},
    {"id":"firing-test","project_id":"tile-portfolio","kind":"research","source":"user-chat","stage":"experiment","confirmed":true,"show_in_preview":true,"sensitive":false},
    {"id":"tile-pair","project_id":"tile-portfolio","kind":"artifact","source":"approved-material","stage":"experiment","confirmed":true,"show_in_preview":true,"sensitive":false}
  ],
  "hooks": [
    {"id":"compare-firing","origin":"kiln-move","research":"firing-test","artifact":"tile-pair","connection":"The move prompted a new firing test.","visitor_action":"Compare two tiles.","discovery":"See which schedule changed the glaze.","direct_path":"Open the written comparison."}
  ]
}
```

For a project-origin story, use a different `research` fact for `origin`. Match research and artifact stages to the exact demonstrated surface rather than promoting older evidence into release proof. The validator returns eligible hook IDs and stages, not the proposed copy or excluded facts.
