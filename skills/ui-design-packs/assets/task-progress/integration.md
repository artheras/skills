# Task Progress

Mount the region beside the current task, not as a separate chat surface. Use compact for daily operation and brief for reading a handoff. Both show the same facts and actions. The default strings are English; adapt labels for the host's locale.

Load `progress.css` and `progress.js`. Call `AriaTaskProgress.render(root, steps, { variant, onRetry, retryPending })`. Each step has a unique `id`, human-readable `title`, `status`, optional plain-text `detail`, and `canRetry`. Supported states are queued, running, failed, unverified, verified and unknown. Unknown input states are shown as unknown, not success. Explicitly clear the steps on project switches or when permission to read them is lost.

Map the CSS variables for surface, text, muted text, border, focus and status accents into the host's theme. Keep status labels visible without relying on color, restore focus to the returned heading or the affected step after user-initiated rerenders, and announce asynchronous changes in the host.

A retry button is shown only for a failed step with `canRetry === true` and a host callback. The callback receives the exact step ID. The host must check current permissions and revision, enforce idempotency, avoid duplicate side effects, and never retry the full workflow from this control. While integrating an asynchronous callback, re-render the pending or authoritative error state. A returned artifact is not proof: set `verified` only after a separately recorded check. Show scrubbed status and links only from the current authorized project.

`fixture.js` and `preview.js` exist to run the original offline preview. Never ship the sample data as actual project records. For native platforms, reuse the state model and information hierarchy, not the web code.
