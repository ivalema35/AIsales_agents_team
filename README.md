# AI Sales Team — new system (Agent Console + Claude agents)

Everything here is the NEW system built with Claude Code. The old CRM (backend/frontend, live on the VPS as `bos-api`) is NOT in this repo; the tools talk to it over its HTTPS agent API (see `agent/docs/AGENT_API_CONTRACT.md`).

## Read first (for a human or a Claude session)
1. `CLAUDE.md` — operator manual and hard rules (approvals, send limits, language).
2. `agent/memory.md` — the system's memory: every decision and why, in order. **This is the new system's memory.md.**
3. `agent/README.md` — owner quick guide. `agent/docs/` — playbook, learnings, API contract, lead agents, style guides.

## Layout
- `.claude/agents/` — 7 sub-agents: scout, qualifier, lead-scraper, lead-researcher, creative, outreach, closer.
- `agent/tools/` — the real work (WhatsApp/email send with owner-approval gate, CRM client, console push, suppression…). Default is dry-run.
- `agent/workflows/`, `agent/prompts/`, `agent/kb/` — lead scraper/researcher workflows, prompts, knowledge base.
- `agent/fastlane/`, `agent/engagement/` — always-on WhatsApp owner lane and engagement sync (runs on the VPS by cron).
- `agent/video/`, `agent/pages/`, `agent/pilot/` — code-rendered campaign videos (sources only, no renders), landing-page builders.
- `agent/deploy/`, `console/deploy/` — VPS deploy scripts (run through `agent/deploy/vps_run.sh`; set `VPS_SERVER` and `VPS_KEY`).
- `console/` — Flask "Agent Console" (what the owner calls the CRM): overview/calendar, leads, campaigns. Tests in `console/tests`.

## Not in this repo (on purpose)
`agent/state/` (leads, approvals, drafts, logs: personal data), `console/data/` (db, secret key), `.env` files, video/audio/image renders. Copy `agent/.env.example` to `agent/.env` and fill your own values. Personal numbers and the server address were replaced by placeholders (`<BOSS_NUMBER>`, `<OWNER_TEST_NUMBER>`, `<VPS_HOST>`, `<PHONE>`).

## Working on a branch
Create a branch, run `python -m pytest console/tests agent/tests`, and append decisions to `agent/memory.md`.
