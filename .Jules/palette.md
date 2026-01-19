## 2025-02-12 - Critical Accessibility in Modals
**Learning:** Destructive confirmation modals (like "Stop Session") require strict focus management. Simply opening the modal isn't enough; focus MUST be trapped or at least moved to the "Cancel" button to prevent accidental confirmation via Enter key. Also, `Escape` key support is expected standard behavior.
**Action:** Always implement `useRef` for the cancel/safe action and auto-focus it on mount. Use `keydown` listeners for `Escape`. Ensure `role="alertdialog"` is used for destructive confirmations.
