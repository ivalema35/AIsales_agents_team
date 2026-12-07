# Ivinfotech Agentic Sales System — Blueprint (researched 2026-10-14)

Sources: 5 parallel research agents (runtime, WhatsApp, India compliance, architecture, existing CRM). Full raw findings with URLs: `research_raw_2026-10-14.json` (same folder). Cost numbers marked (est.) are assumption-based. Not legal advice.

## 0. The goal in one line
Claude-run agents that: discover leads -> enrich -> decide pitch -> build landing page + video -> reach the lead -> handle replies -> log everything in the CRM -> hand a WON lead to a human. Runs 24/7, event-driven. Owner keeps the kill switch and the money/legal decisions.

## 1. Three things in the plan that must change (all verified)
1. **Cold WhatsApp template to scraped/published numbers is NOT allowed by Meta policy** (no B2B or "number is public" exemption; enforcement is reactive: blocks/reports -> template block -> 5/7/30-day send block -> account lock). Our only WABA is at risk. Fix: first touch by **email** (own domain, SPF/DKIM/DMARC, one link, unsubscribe) or website contact form; the email carries the personalised landing page, video link and a **wa.me deep link**. WhatsApp becomes the conversation channel after the lead taps/replies (opens 24h window); capture explicit opt-in in that thread; only opted-in leads get follow-up marketing templates (<=1/week, <=3 touches). Optional paid layer: Click-to-WhatsApp ads (click = user-initiated chat). No calls needed.
2. **24/7 must run on an Anthropic API key (Console), not a Pro/Max login.** Consumer Terms s.3 bans automated/bot access except via API key; Claude Code legal page says products must use API keys. Also: Console monthly spend cap (Start tier $500) -> all calls fail with HTTP 429 until the 1st of next month, silently. Set our own lower workspace limit + alerts.
3. **Autonomy is earned in stages, not day-1.** Model proposes, code disposes: no agent ever holds the WhatsApp token or a send function. Price/discount/contract/legal-claim/complaint messages stay human forever.

## 2. Architecture: workflow spine + bounded agent loops
"24/7" = event-driven + scheduled short sessions, not an immortal loop.

Deterministic CODE (never the model): scheduler/queue/leases/dedupe/retries, lead state machine validation, suppression + STOP routing (EN/HI/GU/Hinglish keywords, BEFORE any LLM), send-window/24h-window/caps/quota checks, recipient resolution, template-param validation, slug allowlist, page/video rendering from specs, deploy + rollback, sending, status webhooks, spend ledger + caps, kill switch, audit log, authz.

Agents (Claude, pinned model IDs; Haiku 5.5 = triage/classify, Sonnet 5.5 = default worker, Opus 5.5 = tier-A strategy + QA judge):
| Agent | Job | Tools (allowlist) | Autonomy |
|---|---|---|---|
| Orchestrator | daily 06:00 IST plan + exceptions; creates bounded tasks | funnel stats, create task (type allowlist), pause lead, ask owner | A2 |
| Discovery | Apify/RERA/Ad Library jobs, dedupe, triage score | apify_run (actor allowlist + max_usd), upsert candidate | A3 |
| Researcher (enrich+qualify) | dossier: facts with source_url, entity verified, contacts, pay/need signals, tier A/B/C | fetch_page via sanitising proxy, maps/ads/MCA lookup, write dossier. NO send/deploy | A3 (may reject, may not contact) |
| Strategist | pitch brief: pain hypothesis from fact_ids, offer, proof points, angle, language, channel | read dossier/proof points/outcomes | A1 |
| Creative | landing page from approved slots + video storyboard; kie.ai/ElevenLabs as spend-capped tools | render/stage tools | A1 (publish needs QA + human OK) |
| QA (veto) | independent context; claims check vs facts/proof points; planted-defect tests | read-only | veto only |
| Outreach/Compliance | builds send proposal; checks opt-in, suppression, caps | propose_* only | A1 -> A3 later |
| Inbox | handles replies inside 24h window; lead-scoped; AI disclosure in 1st message | propose_reply, update lead (bound lead_id enforced in a PreToolUse hook) | A1 -> A2 low-risk |
| CRM Scribe | summaries/timeline notes | write events | A3 |
| Handoff | brief + SLA timer to owner when INTERESTED/WON | notify | A3 |

Risk tiers: R0 read, R1 internal write, R2 reversible external (noindex lead page), R3 irreversible external (WhatsApp/email send, template submit), R4 commitments (price, contract, legal/regulatory claims) = always human.

Control-plane tables to add: tasks (idempotency_key UNIQUE, lease), runs (tokens, cost), tool_calls (written by hook, not model), events (append-only audit = "every activity in CRM"), messages, outbound_queue (model can only INSERT), approvals, suppression (checked at SEND time), facts + proof_points (only allowed grounding for claims), assets (page/video/QA/rollback), spend_ledger + budgets, control_flags (kill switch per scope, autonomy per action class, dry_run, send window, caps), prompt_bundles, eval tables, handoffs.
Lead state machine: DISCOVERED -> ENRICHING -> QUALIFIED|REJECTED -> BRIEFED -> ASSETS_BUILDING -> QA_PENDING -> APPROVAL_PENDING -> READY -> SENT -> DELIVERED -> READ -> REPLIED -> INTERESTED|OBJECTION|QUESTION|NOT_INTERESTED|OPTED_OUT -> HANDOFF_PENDING -> HUMAN_OWNED -> WON|LOST.

Staged autonomy: S0 shadow (dry run, 5-10 leads/day, compare with human labels) -> S1 approve-everything (~10 sends/day, canary flawed drafts to catch rubber-stamping) -> S2 auto low-risk replies inside window (20% audited) -> S3 auto first-touch for tier A/B within caps (10-20% sampled). Automatic demotion on any critical error / spend anomaly / opt-out or block spike / quality drop / injection reaching a tool / owner silent 48h.

## 3. How to run it 24/7 (verified options)
| Role | Runtime | Notes |
|---|---|---|
| 24/7 WhatsApp inbox | **Claude Agent SDK (Python) as a systemd service** on a VPS, Flask webhook -> queue table -> worker per lead conversation | `max_turns` + `max_budget_usd` per run, `permission_mode=dontAsk`, tools allowlist, PreToolUse hooks (deny send unless opted in/in window/under caps), kill-switch row checked before every turn. ~1 GiB RAM + 1 CPU per concurrent agent. |
| Daily discovery/enrich/outreach batch | **cron/systemd timer running `claude -p --bare`** with `--max-turns`, `--max-budget-usd`, `--allowedTools`, `--permission-prompts none`; Batch API (-50%) for overnight bulk drafting | `--bare` is required on servers (otherwise project hooks/MCP load) and needs ANTHROPIC_API_KEY. |
| Long creative jobs (page + video) | Agent SDK job on the VPS (data stays with us) or **Managed Agents** session (beta; $0.08/running hour + tokens; not ZDR/HIPAA eligible) | Publish-to-site must be a custom tool that waits for an approval flag in our DB (custom tools bypass permission policies). |
| Not suitable as the always-on runtime | Claude Code Routines / Channels / `/loop` / GitHub Actions | Routines run with no approval prompts and all connectors can write; 1-hour min schedule; subscription-bound. |

Ops must-haves: non-root user, EnvironmentFile 0600, egress allowlist/proxy, /healthz, JSON logs per turn (cost, tokens, tool calls), daily spend reconciliation vs Console usage, dead-man switch (no human approval for 48h -> drop to S1), SIGTERM handling, webhook dedupe on wamid (webhooks are not durable).

## 4. Access / things we need (checklist)
- Anthropic **Console workspace + API key** (dedicated), workspace spend limit below tier cap, billing alert. Key goes into a server env file, never chat.
- A **server/VPS** for the worker (Linux, ffmpeg + Playwright image) — non-root user. The existing VPS has root creds that must be rotated first.
- **CRM code + DB access** via a git repo (the local snapshot is from 2026-09-11 and lacks the DB/.env). Deploy path with rollback.
- **Email sending**: a business mailbox/domain (e.g. sales@ivinfotech.com) + SMTP/ESP, SPF/DKIM/DMARC.
- **WhatsApp**: Meta Business Verification status, display-name approval, a dedicated outreach number (separate portfolio from critical customer-service number), BSP INR migration before 2026-12-31, live INR rate card from the BSP.
- Tool keys with scoped budgets: Apify (rotate the leaked token), kie.ai, ElevenLabs **paid plan** (free-plan audio is not commercially usable), Serper/Google if needed.
- Owner alert channel (WhatsApp utility template to owner + email/Slack) and a human who acknowledges handoffs within an SLA.
- Decisions: autonomy stages, daily send caps, what the agent may promise, languages (EN/Hinglish/Gujarati).

## 5. Existing CRM (sales.ivinfotech.com) — what exists / gaps (from snapshot @ git 9732be8)
Exists: job queue, agent_events audit table, human approval inbox (todo_items), per-campaign send approval, suppression list, STOP + auto-reply classifiers, kill-switch settings (default OFF).
Gaps (fix before any pilot):
1. Inbound drops every non-text message -> template **Yes/No button taps vanish**; also voice notes/images (Indian SMEs often send voice notes). api/inbound.py:121-139.
2. Unknown senders dropped (leads messaged by ad-hoc scripts have no CRM row) + phone normalisation mismatch.
3. **One shared admin session**, no scoped agent credential (same session can flip send switches, overwrite .env, self-approve todos).
4. No agent tasks/runs/tool-call ledger, no spend ledger.
5. **Kill switch is checked in scheduler ticks, not in send functions.**
6. Template sender cannot send the approved video + URL-button template; every real send so far bypassed the CRM (no OutreachLog row -> replies unmatched).
7. No push handoff (INTERESTED/CONVERTED hooks); admin alerts use free-form WhatsApp (only valid inside 24h window).
8. Landing-page deploy edits production app.py per lead (CAMPAIGN_PAGES) + HUP; needs a generic data-driven /campaign/<slug> route + versioned backups + delete-slug rollback.
Security: inbound webhook is unsigned/guessable (forged STOP/INTERESTED possible) -> verify X-Hub-Signature-256 or secret path + rate limit; campaign-approval links are unauthenticated GET (email scanners can trigger them); phone numbers in logs; everything runs as root; leaked keys still unrevoked (Apify, ElevenLabs, SSH root key, kie.ai key file).
Reusable as tools (after parametrising + spend caps + idempotency): wa_tpl_submit.py, wa_send_lead.py (prototype), deploy_campaign*.sh, kie_*.py, story_anim3.py (Windows-bound: reference implementation).
Safest first integration: complete the **inbound side** first (sends nothing, mandatory, testable with the owner's two numbers), then a read-mostly `/api/v1/agent/` blueprint with its own bearer key (get leads/timeline, append events, POST proposals into todo_items; no send/approve/settings routes).

## 6. India / platform compliance (as of 2026-10-14)
- DPDP Act 2023 + Rules (G.S.R. 846(E), 13 Nov 2025): core duties start ~13 May 2027 (MeitY floated 13 Nov 2026; no amendment found). No B2B/legitimate-interest ground; only s.3(c)(ii) "data the person made public" (untested). Build now: privacy notice, opt-out/suppression, retention limit, audit log, security.
- TRAI TCCCPR covers SMS/voice only (not WhatsApp/email). No India anti-spam law; cold B2B email is lawful; Gmail/Yahoo/Microsoft rules are the gate. Do NOT send SMS/voice from the agent.
- Platform terms bind harder than law: WhatsApp opt-in; LinkedIn/X/Maps scraping or automation = avoid; Meta pages/Ad Library = risky but tolerated as signal; no guessed/bought emails.
- Allowed: business-published contacts, statutory registers (GujRERA, MCA), reply to a lead who messaged first, personalised page on an unguessable noindex slug. Avoid: fake/composite testimonials, deepfakes, using a third party's brand/logo without basis, follow-up after STOP/complaint.
- AI disclosure in the first message of every conversation; never imply a human (Anthropic AUP; also good for WhatsApp quality). Don't train/fine-tune on WhatsApp Platform data for shared models. Keep the agent task-focused (Meta bars general-purpose AI assistants on the platform).
- Content: ASCI AI-labelling guidelines take effect ~late Dec 2026/1 Jan 2027. ElevenLabs free-plan audio and kie.ai commercial terms must be checked before sending videos to leads.

## 7. Economics (est.)
- LLM ~ $0.49 per fully worked lead (Sonnet-class stages, Haiku triage, caching) + ~$1.5/day fixed -> ~ $11 / $26 / $50 per day at 20 / 50 / 100 leads (pessimistic x2.5). Prices verified: Sonnet 5.5 $2/$10 per MTok, Haiku 5.5 $0.10/$0.50, Opus 5.5 $4/$20.
- Bespoke kie.ai storyboard video ~ $1.25/lead = 2.5x the whole LLM bill -> tier it: A bespoke, B template video + caption overlay, C page only.
- Apify ~ $0.05 per surviving lead. WhatsApp India (ex-GST): marketing ~Rs 0.86/delivered msg, utility ~Rs 0.115; since 2026-10-01 in-window free-form replies are billable after 1,000 free/number/month. New portfolios capped at 250 unique recipients/24h until Business Verification (then 2,000).
- Real cost driver is the owner's review time (SaaStr-style: 15-20 h/week across several agents) — design the approval UI for batch review.

## 8. Build order
- **P0 (week 0-1):** security cleanup (rotate keys, kill root SSH key, non-root worker), CRM: inbound fix (buttons/media/orphans + signature), agent API key + human-only approvals, control-plane tables, deterministic sender with dry-run, suppression at send, **real kill switch**, spend ledger, hooks skeleton, generic /campaign/<slug>.
- **P1 (weeks 1-3):** S0 shadow: Researcher + Strategist + Creative + QA on 5-10 leads/day; owner digest; eval set from our labelled pilot leads (Shree Infra, RERA/Maps/Ads A/B leads, the 29 trigger leads).
- **P2 (weeks 3-6):** S1 approve-everything ~10 sends/day, email first-touch + wa.me; Inbox agent proposing replies; handoff channel; baselines over first 300-500 sends.
- **P3:** S2 auto low-risk replies + audit sampling; weekly learner + regression gate.
- **P4:** S3 auto first-touch for A/B within caps. Consider Managed Agents once out of beta.
Each phase ends with a written go/no-go against numeric criteria (agreement with human labels >=80%, QA catches 100% planted defects, 0 policy-gate bypasses, >=90% unedited approvals over last 50, etc.).

## 9. Known unknowns
Meta opt-in for CTWA clicks is not explicit; 2026-10-01 pricing details came partly from vendors (re-check in a real browser/BSP); Managed Agents beta may change; DPDP effective date may move; live CRM code may differ from the 2026-09-11 snapshot; "RemoteTrigger" tool exists in this session but is not documented — don't depend on it.
