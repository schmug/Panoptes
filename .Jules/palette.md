## 2026-01-26 - API Keys Modal Accessibility
**Learning:** Common modal pattern lacked basic accessibility attributes (role="dialog", aria-labelledby) and form inputs were missing label associations.
**Action:** Always check `htmlFor` and `id` pairing in form components and ensure modals have appropriate ARIA roles.
