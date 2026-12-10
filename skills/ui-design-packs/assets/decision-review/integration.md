# Decision Review

Use this after editing and before a consequential action, not for reversible navigation or ordinary inline edits. The component is a read-only summary with an optional “Edit destination” affordance. Loading and opening it never submit anything.

1. Load `review.css` and `review.js`, then call
   `AriaDecisionReview.render(root, {state: "draft", action, destination, consequence, details}, {onEdit})`.
   Pass plain strings. `details` is an optional array of `{label, value}` objects.
2. Keep form inputs in the host. When the user returns from an edit, render the latest draft and focus the returned heading. Map the scoped CSS variables in the host theme rather than changing the project's palette.
3. When the underlying revision has changed, render `stale`; if the host can't read the draft, render `unavailable`. Both remove the old summary. Never render a previous user's or project's details during transition.
4. The host may place its own explicit confirmation separately and must revalidate identity, scope and draft revision on submission. This UI never authorizes, sends, stores or confirms anything.

The interactive preview uses synthetic data and local in-memory edits. The example does not contact a service or submit an actual draft. On native platforms, reuse the information hierarchy and states with native components, not the web implementation.
