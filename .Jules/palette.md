## 2026-01-01 - Form Accessibility Patterns
**Learning:** React forms often rely on visual layout rather than semantic HTML, leading to accessibility gaps where inputs are not programmatically associated with their labels. Adding `htmlFor` and `id` pairs is a simple, high-impact fix that also improves click usability (clicking label focuses input).
**Action:** Always check `htmlFor` and `id` pairing when reviewing form components, especially those using `div` wrappers for styling instead of nesting inputs within labels.
