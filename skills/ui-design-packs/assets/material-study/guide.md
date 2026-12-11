# Make an object feel built

Compare the same object, crop, front camera, key light and backdrop. Inspect the silhouette and proportions in a neutral blockout first. Then add modeled edge breaks, board thickness, gaps, mounted parts and distinct short contact shadows. Material is last: it must not conceal a weak silhouette or fake the depth of an opening. In this shelf study the soft floor and short contact layers are authored studio shadows, not measured lighting.

Open `index.html` for three front frames, then the rear inspection. The cable opening is cut through modeled board geometry, with a rim and recessed interior behind it. The object and dimensions are fictional. Assets are original Apache-2.0 renders, not product photos and not a manufacturing spec. `scene.mjs` is editable authored geometry, cameras and procedural material. It uses the Three.js 0.187.0 API in a separate browser renderer with a local import map resolving `three` and `three/addons/`; the Skill preview does not require Three.js or a network. A renderer can call `window.study.render(0|1|2, "front"|"rear")` and export the final object alone via `window.study.glb()`. Floor/contact layers are studio presentation and are not exported. Do not install or execute dependencies in a user's project just to inspect this sample.

## Adapt to the user’s object

| Surface | First cue to check | What to avoid |
|---|---|---|
| Timber | Grain runs with each board; join lines interrupt it. A soft key reveals a narrow bevel. | One tiled wood image across doors or end grain that looks like face grain. |
| Ceramic | Slight rim or wall thickness, a broad smooth highlight and a contact shadow at the foot ring. | Flat chalk or mirror highlights when the actual glaze is satin. |
| Metal | A broad or narrow reflection from a known light source, edge finish, and directional roughness only when appropriate. | Making all metals mirror-like or copying a walnut warmth into the object. |

Use the real project geometry, user-approved palette, actual material references and a task-relevant view. On a phone or with reduced motion offer stills showing the same finish and critical details. Keep evidence and product measurements explicit; use real measurements from the owner rather than deriving them from a render. See the neighboring depth study before deciding whether the user needs interactive 3D at all.
