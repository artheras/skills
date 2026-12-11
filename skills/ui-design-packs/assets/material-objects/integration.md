# Relay / 3D material objects

An original abstract product object, not Arthera hardware or a customer product. Each finish is an editable glTF 2.0 binary model (GLB) with named meshes and PBR surface settings. Both models contain the same geometry and scale and use no external textures or sidecar files. Grounding, lights, and camera are not baked into the models.

- **Slate**: an ink-blue satin body, brushed seam, and pale inlay; use a quiet cool-neutral backdrop so the silhouette reads.
- **Porcelain**: warm ceramic, graphite trim, and a small brass-colored inlay; use a warm dark backdrop for contrast, or add a background beneath very light presentations.
- Four transparent PNGs contain actual renders: one matched studio view and one matched low angle for each material. The same lighting and cameras make the finishes comparable. The static gallery uses these PNGs only, needs no network/GPU, and shows a default even if JavaScript is unavailable. The angle switch swaps rendered images, not a live orbit.
- Use the GLB in an existing modeling or rendering workflow when geometry or viewpoint needs editing. Prefer the PNG when nothing needs to move. Place primary labels and controls outside the art; do not autoplay an ornamental orbit. Use empty alt text for purely decorative use, meaningful alt text if the object communicates something.
- Original model, art and source are Apache-2.0. The optional authoring source and recipe require an independently installed Three.js 0.180.0, which is not bundled. Copy `render-recipe.html.txt` as `render.html` beside `relay-source.mjs` and `node_modules`, serve that folder locally, and call `window.exportRelay("slate")` or `window.exportRelay("porcelain")` to obtain the Base64 GLB and PNG exports. No account or CDN is needed.
