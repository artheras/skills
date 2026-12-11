# Relay / open, hold, close

Use separation to explain how three layers fit, not as an idle loop. The base is anchored, the cap lifts before the inner layer offsets, the separated pose holds, then the inner layer returns before the cap closes. The editable glTF 2.0 GLB uses named groups `Relay_Base`, `Relay_Inner`, `Relay_Cap` and one 3.75 s clip `Relay_Open_Hold_Close`, with translation on only the two moving groups. Play once after an explicit action in an existing 3D viewer and stop in the assembled pose.

- Web example: offline prerendered WebM (with MP4 fallback) and start/end-independent stills. The preview does not require WebGL, never autoplays, works with keyboard, pauses when reduced motion is newly enabled, and still allows explicit opt-in. Two still buttons tell the same story without playback.
- Video: the packaged silent 720-square MP4 uses a fixed camera and background; use the two transparent stills if no motion is needed. Reframe a fresh render instead of cropping away separating parts for vertical/wide video.
- Editing: the optional source uses Three.js 0.180.0 (not bundled). Copy `render-motion.html.txt` to `render.html` next to `relay-motion.mjs`, expose the Three.js `node_modules` there, retain `../material-objects/relay-source.mjs`, and serve the workspace locally. `window.relayMotionBundle()` returns Base64 GLB and both stills; `window.relayFrame(time, true)` exports a transparent PNG for each queried time. For compositing, sample 0–3.75 s at the needed frame rate rather than trying to extract alpha from the opaque MP4.
- Acceptance: check the first, expanded, and final poses; base must not move, all part edges must stay inside the crop, and both moving groups must return exactly to zero translation. Import the GLB independently before handing it off. Keep the content explanation available without video.

Original model, renders, and authoring source: Apache-2.0. Abstract visualization only, not a hardware model.
