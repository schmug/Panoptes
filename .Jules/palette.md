## 2024-05-22 - Form Accessibility Pattern
**Learning:** Found inconsistent form labeling in `NewSession.jsx`. Inputs were nested in divs with labels but lacked explicit `htmlFor`/`id` association, which hurts screen reader users.
**Action:** Consistently apply `htmlFor` on labels and `id` on inputs, ensuring a robust programmatic connection.
