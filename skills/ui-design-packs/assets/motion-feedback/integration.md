# Motion & Feedback

Use movement to connect a user action with changed content. Text and structure must explain the same thing without animation.

- **Workflow feedback.** Load `motion.css` and `feedback.js`; call `AriaMotionFeedback.mount(root).set(state, detail)` on an empty, dedicated host. Mount once before updates; the stable polite status region is not remounted on repeated states. Supply only the current, authorized task's real state. Reset it to idle (with no detail) when task access or identity changes. The widget never performs actions, guesses progress or verifies results. Use actionable failure copy next to the existing retry control.
- **Disclosure.** Use `<details class="am-disclosure"><summary>…</summary><div class="am-disclosure-content">…</div></details>`. Native keyboard and expanded state work without JavaScript. The entry animates only while opening; closing does not delay removing content from navigation.
- **Panel entry.** Use `am-enter` on newly visible supplementary content, not on the whole page. Manage selection and focus in the host. Never stagger essential controls just for effect.

Defaults: 140 ms for the chevron, 220 ms for a small entry or confirmation, 5 px maximum entry travel. The waiting marker spins at most four turns, then stops while the “In progress” text remains. Reduced motion removes the animations and transitions, not the icons, wording, or functionality. An ancestor with `am-static` can reduce motion further; it must not override a system request for reduced motion.

Run the offline fixture with the keyboard in both modes. Check that completion and failure remain readable, controls work identically, focus does not move on status updates, and no animated decoration is the only status cue. The preview uses simulated outcomes, not real task evidence.
