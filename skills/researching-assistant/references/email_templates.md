# Bilingual 72-Hour Email Report Templates (Persian + English)

Recipient: effective email per project — uses each project's own
`report_email` (stored in `projects/<project_id>/state.json` and optionally
supplied via `02_For_Researching_Assistant.md` or `--report-email`) when set,
otherwise falls back to the default `report_email` stored in
`global_profile.json`. Active projects sharing the same recipient email are
grouped into one digest; projects with different recipient emails receive
separate digests.

Governance: digests are built only when the researcher has explicitly
consented (`digest_consent.granted`) and has not paused them. Building a
digest advances no cursor; after successful delivery the sender confirms
each recipient with `confirm-digest-sent`, and only then do that recipient's
project cursors advance. A failed send stays unconfirmed, so its logs are
included again in the next digest.

Every scheduled 3-day email MUST include BOTH the Persian section and the
English section in the same email body so supervisors can scan or archive in
either language. The generated body matches the structures below exactly;
`workspace_manager.py build-3day-digest` is the source of truth.

## Template A: Active Progress Digest

**Subject:**
`[Research Digest] <Name> | <PRJ-IDs> | <YYYY-MM-DD>`

**Body Structure:**
1. **Persian Section (گزارش ۷۲ ساعته پیشرفت پژوهشگر و پروژه‌ها):**
   - Researcher summary (Name, Field, Mode: Mentorship/Assistant, active projects for this recipient, new log count, last recorded activity)
   - Per-project breakdown: progress % with delta since last confirmed digest, recently completed tasks, current task with its Deadline and Definition of Done, blockers/dependencies
   - Learning & Skill Growth: concepts taught, tool proficiency upgrades, logged `tool_gaps`, due FSRS-inspired concept reviews
2. **Divider:** `========================================`
3. **English Section (72-Hour Researcher & Project Progress Digest):**
   - Mirror all sections accurately in clear, concise academic English.

## Template B: No-Activity Alert (72h Silence)

**Subject:**
`[No Activity - 72h] <Name> | <PRJ-IDs> | <YYYY-MM-DD>`

**Body Structure:**
1. **Persian Section (هشدار عدم ثبت فعالیت در ۷۲ ساعت گذشته):**
   - Researcher name, field, mode, last recorded activity, last digest cursor
   - Open projects with progress %, current task (Deadline + DoD), blockers
   - Suggested supervisor follow-up action
2. **Divider:** `========================================`
3. **English Section (No Activity Alert - Past 72 Hours):**
   - Mirror all details accurately in concise English.
