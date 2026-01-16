## 2026-01-05 - Form Accessibility & Feedback
**Learning:** React components using `lucide-react` should use `Loader2` with a `.spin` class for loading states to maintain consistency. Standard inputs must explicitly link labels using `htmlFor` and `id` to ensure screen reader support, as implicit wrapping isn't always reliable or used.
**Action:** Always verify `htmlFor`/`id` pairing on form inputs and use the standard `Loader2` pattern for async buttons.
## 2026-01-16 - Accessible Modals Pattern
**Learning:** Custom modals (e.g., `StopConfirmDialog`) often miss standard a11y attributes (`role="dialog"`, `aria-modal`) and focus management, leading to poor keyboard experience.
**Action:** Use a reusable `Modal` component with built-in accessibility or rigorously apply ARIA/focus patterns to all custom dialogs. Also use `useRef` for unstable props in `useEffect` to prevent focus jumping.
