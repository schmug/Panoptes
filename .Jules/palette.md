## 2025-02-18 - Accessibility: Missing Label Associations
**Learning:** React components in this codebase (e.g. ApiKeysModal, SettingsPage) frequently use visual labels without semantic `htmlFor`/`id` association, breaking screen reader navigation.
**Action:** Systematically check for and add explicit label associations when modifying any form component.
