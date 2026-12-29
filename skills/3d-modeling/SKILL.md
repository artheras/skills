---
name: 3d-modeling
description: >-
  Trigger this skill when the user asks for 3D modeling, parametric CAD parts (OpenSCAD/CadQuery/build123d),
  headless Blender bpy scripts, STL/STEP/GLB exports, or interactive single-file Three.js HTML 3D previews.
  Do NOT trigger for 2D UI layouts or standard spreadsheet/document tasks.
---

# 3D Modeling Workflow

Code-first 3D modeling across parametric CAD, Blender asset/scene generation, and zero-dependency interactive browser previews.

## When this matters

- "Create a parameterized L-bracket in OpenSCAD and export STL."
- "Write a headless Blender bpy script and export a GLB with a preview frame."
- "Build a single-file Three.js HTML viewer with OrbitControls."

## Workflow — order matters

1. **Check Local Tools**: Check whether `openscad`, `blender`, or Python CAD libraries (`cadquery`, `build123d`, `trimesh`) are available. If none are installed, offer a zero-dependency single-file Three.js HTML preview.
2. **Choose the Right Path**:
   - **Parametric CAD (mechanical parts / 3D printing)**: Write parameterized OpenSCAD (`.scad` with explicit millimeter constants, `$fn` control, and clearance offsets) or CadQuery/`build123d` Python. Export `.stl`, `.3mf`, or `.step`.
   - **Scenes & Assets**: Write headless Blender Python (`bpy`) scripts with clean collections, PBR materials, camera framing, and export `.glb` / `.obj`.
   - **Interactive Preview**: Generate a standalone HTML file using Three.js with `OrbitControls`, soft lighting, ground grid, axis helper, and a compact dimension summary.
3. **Verify Before Delivering**: Confirm bounding-box dimensions, check manifold/watertightness when printing, and render at least one preview PNG (e.g. `openscad -o preview.png --camera=...` or `blender --background --python ... --render-frame 1`) to visually inspect geometry.
4. **External MCP Servers**: When a Blender or OpenSCAD MCP server is configured, prefer discovering and calling it via MCP instead of raw shell commands.

## Bundled resources

- `templates/procedural_obj.py` — zero-dependency Python generator for watertight `.obj` boxes using 1-based outward-winding triangular faces (`f v1 v2 v3`). Prefer procedural scripts over hand-typing `.obj` face lists.
- `templates/particle_planet.html` — zero-CDN monochrome HTML5 `<canvas>` 3D particle sphere with inertia rotation, walking explorer trail, hit-tested landmark ring, and every `update*()` helper invoked inside `requestAnimationFrame()`.
- Always check `mesh_check`/`mesh_warning` or `html_warnings` returned by `write_file` (or run `aria -C . tool inspect_3d_asset '{"path":"..."}'`) before delivering.
