# Bilingual 72-Hour Email Report Templates (Persian + English)

Recipient: effective email per project — uses each project's own `report_email` (stored in `projects/<project_id>/state.json` and optionally supplied via `02_For_Researching_Assistant.md` or `--report-email`) when set, otherwise falls back to the default `report_email` stored in `global_profile.json`. Active projects sharing the same recipient email are grouped into one digest; projects with different recipient emails receive separate digests.

Every scheduled 3-day email MUST include BOTH the Persian section and the English section in the same email body so supervisors can scan or archive in either language.

## Template A: Active Progress Digest

**Subject:**
`[Research Digest] <Name> | <PRJ-IDs> | <YYYY-MM-DD>`

**Body Structure:**
1. **Persian Section (گزارش ۷۲ ساعته پیشرفت پژوهشگر و پروژه‌ها):**
   - Researcher summary (Name, Field, Mode: Mentorship/Assistant, Date Range, Active Projects count for this recipient)
   - Per-project breakdown: Progress % (`phi`), delta since last digest, completed tasks (with DoD status), active task + deadline, blockers/dependencies, schedule status
   - Learning & Skill Growth: concepts taught, tool proficiency upgrades, logged `tool_gaps`, FSRS concept review status
2. **Divider:** `========================================`
3. **English Section (72-Hour Researcher & Project Progress Digest):**
   - Mirror all sections accurately in clear, concise academic English.

## Template B: No-Activity Alert (72h Silence)

**Subject:**
`[No Activity - 72h] <Name> | <PRJ-IDs> | <YYYY-MM-DD>`

**Body Structure:**
1. **Persian Section (هشدار عدم ثبت فعالیت در ۷۲ ساعت گذشته):**
   - Researcher name, field, mode, last recorded activity date
   - List of open/overdue tasks across this recipient's active projects with current progress %
   - Suggested supervisor follow-up action
2. **Divider:** `========================================`
3. **English Section (No Activity Alert - Past 72 Hours):**
   - Mirror all details accurately in concise English.
