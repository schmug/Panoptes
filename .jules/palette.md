## 2026-01-05 - Form Accessibility & Feedback
**Learning:** React components using `lucide-react` should use `Loader2` with a `.spin` class for loading states to maintain consistency. Standard inputs must explicitly link labels using `htmlFor` and `id` to ensure screen reader support, as implicit wrapping isn't always reliable or used.
**Action:** Always verify `htmlFor`/`id` pairing on form inputs and use the standard `Loader2` pattern for async buttons.

## 2026-01-05 - Modal Accessibility
**Learning:** Custom modal implementations must explicitly include `role="dialog"`, `aria-modal="true"`, and `aria-labelledby`/`aria-describedby` to be accessible to screen readers. Focus management (e.g., `autoFocus` on the safe action) is also crucial for preventing accidental destructive actions.
**Action:** Ensure all custom dialogs have proper ARIA roles and focus management.
