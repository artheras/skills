---
name: figma-design-sync
description: >-
  Inspect a supplied Figma design and translate its actual layout, assets, and
  available tokens into the existing project's components. Trigger for
  "convert Figma to code", "把 Figma 设计转成代码", "从 Figma 导出图标/切图",
  or "sync design tokens from Figma". Requires a Figma reader or exported data;
  asset export and variable sync depend on the connector’s capabilities.
  Do NOT trigger for creating a new Figma design or choosing an unrelated style.
---

# Figma Design Sync

Use observed Figma data and the project's existing conventions. Identify which
parts of the requested translation the connected tools can actually support.

## Capability check

1. Resolve the file URL/key and requested node. Read the project's design
   conventions before selecting fonts, colors, spacing, or icon libraries.
2. Discover the connected reader, node inspection, asset export, and variable
   capabilities. Read [references/runtime-capabilities.md](references/runtime-capabilities.md)
   when selecting the runtime tools. In current Aria Code, `aria.figma.read_file`
   reads the file tree; `aria.figma.comments` reads comments. Do not invent
   `aria.figma.nodes`, `aria.figma.export_images`, or `aria.figma.variables` calls.
3. If a capability is missing, identify the affected deliverable. Continue the
   work supported by available data; request an exported asset or variable file
   only when that input is necessary. Never claim a token sync or asset export
   completed when only a file tree was read.

## Translate the design

1. Inspect the requested nodes and record the source file/node identifiers.
   Read only the tree depth needed to recover their layout and component data.
2. Map AutoLayout into the project's layout system. Map main-axis and cross-axis
   alignment independently; translate pixel gaps and padding through actual
   project tokens, rather than treating a Figma pixel value as a Tailwind scale key.
3. Preserve typography, fills, borders, and radii using existing tokens when they
   match. Record unresolved mappings rather than silently choosing a new style.
4. Export assets only through an available, authorized export capability. Use
   SVG for suitable vector assets and appropriately scaled PNG for raster art.
   Preserve required SVG definitions such as gradients, clipping paths, and masks.
5. Sync variables only when actual variable/mode data is available. Preserve
   Light/Dark modes and aliases. Show the token diff and keep unrelated tokens.
6. Implement in the project's existing stack. For chat UI structure, load
   `conversational-ui-restraint` if installed; its absence does not prevent a
   translation from the supplied design.

## Completion

Verify the affected component in the project's normal preview or browser at the
requested viewport. Report the file/node source, components and assets produced,
checks performed, and remaining capability or data gaps. Without a visual check,
label the implementation unverified rather than pixel-perfect.
