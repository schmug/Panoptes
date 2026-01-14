## 2026-01-05 - Form Accessibility & Feedback
**Learning:** React components using `lucide-react` should use `Loader2` with a `.spin` class for loading states to maintain consistency. Standard inputs must explicitly link labels using `htmlFor` and `id` to ensure screen reader support, as implicit wrapping isn't always reliable or used.
**Action:** Always verify `htmlFor`/`id` pairing on form inputs and use the standard `Loader2` pattern for async buttons.
