# Form & Save

Use this pattern for a small, existing settings form, not consequential approvals. Load Motion & Feedback's `motion.css` and `feedback.js`, followed by `form.css` and `form.js`. The component uses native text, email, and textarea inputs. Runtime HTML/CSS/JS remains portable; the shared `contracts.d.ts` documents the host interface.

- Pass a label, stable unique field IDs, and the current record values to `AriaFormSave.mount(container, model, {onSave, onDirtyChange?})`. The browser checks required fields and email format; the host remains responsible for validation, authorization, concurrency and real persistence. Render actionable safe text for any additional validation policy in the host.
- `onSave` receives the exact frozen snapshot, not a mutable view of the form. Return `{status:"saved"}` only after actual persistence. A failure or rejected promise leaves the user's entries intact. The retry button saves the **current** draft. Do not use this widget's status as proof that any external action occurred.
- A successful response marks only the submitted version saved. If the user changed another field while waiting, newer values remain visible and dirty. Use `isDirty()` or `onDirtyChange` to connect the host's existing navigation guard; the component does not intercept page navigation.
- Call `destroy()` when the active record or authorization changes. This removes the old draft and ignores late responses. It does not cancel a host write already sent; use the host's request cancellation and revision checks where needed.
- Test invalid inputs by keyboard, a failed save followed by retry, edits during a delayed save, and stale results after changing records. The packaged SVG is decorative and original (Apache-2.0); it is not required for the component.
