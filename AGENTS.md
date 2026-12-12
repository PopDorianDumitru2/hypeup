# HYPEUP — Engineering & AI Agent Operating Rules

## 1. Hard Folder Ownership (DO NOT CROSS BOUNDARIES)
- **SWE 1 (Frontend & Demo UX):** `apps/web/` (Port `3000`)
- **SWE 2 (Backend, Escrow & Apify):** `apps/api/` (Port `8000`)
- **SWE 3 (AI Brand Auditor & Clip Slicer):** `services/ai-worker/` (Port `8001`)
- **Shared (`contracts/`, `AGENTS.md`, root configs):** Ask verbally across the table before modifying.

NEVER edit files outside your assigned lane unless explicitly instructed by the user.

## 2. Mandatory Git User Attribution on ALL Markdown Edits
Whenever you add, edit, or update ANY entry in `STATUS.md`, `DECISIONS.md`, or any other `.md` file:
1. Run `git config user.name` first to resolve the current developer's identity (fallback to `git config user.email` if unset).
2. Prefix EVERY added/updated line or section with:
   `[YYYY-MM-DD HH:MM] [@<git_user>]`
3. NEVER delete or overwrite another developer's active rows in `STATUS.md`. Only update rows belonging to your own `@<git_user>`.

## 3. Sync Discipline (Read Before Coding, Write After Coding)
- **Before starting any task:** Read `STATUS.md`, `DECISIONS.md`, and `contracts/` to stay synced with teammates.
- **When starting a task:** Add/update your current task in `STATUS.md` under `In Progress` with your branch name and `@<git_user>`.
- **When changing an API route, port, env var, or JSON field:** Append a 1-line entry to `DECISIONS.md` immediately and update `contracts/`.
- **When finishing a task:** Move your item to `Done` in `STATUS.md` (with commit hash or PR summary), and run your lane's typecheck/build before claiming done.

## 4. Hackathon Guardrails
- Keep `main` always runnable. Work on short-lived branches (`feat/<lane>-<topic>`).
- No real Meta/TikTok OAuth, no custom YOLO training, no interactive timeline editor.
- Always keep deterministic `.mp4` upload + mock/cached fallback working for the live stage demo.
