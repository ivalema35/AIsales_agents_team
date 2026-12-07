export const meta = {
  name: 'demo-responder-review',
  description: 'Three independent reviewers try to break the WhatsApp demo responder (abuse/safety, correctness/concurrency, message text + policy) before it is deployed',
  phases: [{ title: 'Review', detail: 'safety, correctness, conversation/policy lenses in parallel' }],
}

const ROOT = 'C:/Users/Administrator/Desktop/AISales_agent_team'
const FINDING = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['safe_to_deploy', 'fix_first', 'do_not_deploy'] },
    summary: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          where: { type: 'string', description: 'file and function / test name' },
          scenario: { type: 'string', description: 'the concrete inputs/state that cause the problem' },
          impact: { type: 'string' },
          fix: { type: 'string', description: 'the exact code or wording change' },
        },
        required: ['severity', 'where', 'scenario', 'impact', 'fix'],
      },
    },
  },
  required: ['verdict', 'summary', 'findings'],
}

const CONTEXT = `
CONTEXT: IV Infotech (Mehsana, Gujarat) built a WhatsApp DEMO RESPONDER that lives INSIDE its CRM webhook (Flask + SQLAlchemy + SQLite, 3-4 gunicorn workers, runs 24/7 on a VPS). A real-estate developer who got our marketing template taps "Yes, send the demo" (or writes "send the demo") and gets a FIXED, no-AI conversation: intro, 3 questions as tap buttons (budget, type, best time), a sample visit time, a sample "hot buyer" card, then an offer ("Yes, contact me" / "No, thanks"). It only ever REPLIES to someone who wrote first (inside WhatsApp's 24 h window). It is OFF by default; mode flag 'demo_mode' = off | test | on is changed ONLY by the owner's own WhatsApp message ("DEMO ON/TEST/OFF/STATUS", whole message, sent from the owner's number through the secret-verified webhook); "DEMO RUN [project]" lets the owner run the demo on his own phone. "STOP ALL" (the existing 'paused' flag) silences it. The CRM's own inbound handler (api/inbound.py: record_inbound) runs FIRST and already does STOP suppression; the demo hook runs AFTER it. The WhatsApp provider is a Meta-compatible BSP; messages are sent with plain HTTP POSTs (services/demo_responder.py::_post, replaced by a fake in tests).
FILES (read them fully): ${ROOT}/backend/services/demo_responder.py (the module), ${ROOT}/backend/api/inbound.py (the two hooks: demo_responder.maybe_handle_lead_message after record_inbound / quick-reply handling, and demo_responder.after_owner_message after owner_channel.handle_owner_message), ${ROOT}/backend/services/owner_channel.py (new _DEMO_MODE_RE / _DEMO_RUN_RE in apply_owner_command), ${ROOT}/backend/database/models.py (DemoSession, DemoSeen at the end), ${ROOT}/backend/database/schema.sql, ${ROOT}/backend/services/demo_projects.json, ${ROOT}/backend/tests/test_demo_responder.py (32 tests, all pass), supporting code: ${ROOT}/backend/services/agent_service.py, ${ROOT}/backend/services/inbound_service.py, ${ROOT}/backend/services/whatsapp_message.py, ${ROOT}/backend/cognition/hard_classifiers.py, ${ROOT}/backend/services/outreach/suppression.py.
HOW TO RUN TESTS: cd ${ROOT}/backend && venv\\Scripts\\python.exe -m pytest tests -q   (use PowerShell or git-bash; set PYTHONIOENCODING=utf-8). 229 tests pass today.
YOU MAY write temporary experiment tests, but ONLY as files named backend/tests/zz_review_<yourlens>_*.py and you MUST delete every such file before you finish (leave the repo exactly as you found it). Do NOT edit any other file. Do NOT touch the network, the VPS or any real credentials (the test suite blocks the network).
Your job is to find REAL defects: reproduce each one with a concrete scenario (ideally a failing experiment test you ran), do not pad the list with style opinions. If something is fine, say so briefly. Rank by severity: blocker = could send unwanted/unsafe messages, break the existing inbound or owner-approval flow, or lose the opt-out promise.`

phase('Review')
const lenses = [
  { key: 'safety', prompt: `You are an offensive-minded security and abuse reviewer. ${CONTEXT}
YOUR LENS: try to make it misbehave. Ideas: a stranger who is not the owner turning it ON or making it start for others; spoofing the owner (what exactly protects the owner path? trusted flag, exact number match); starting a demo for someone who never wrote first; bypassing caps (per number 2/day, 40 sessions/day, 400 messages/day, unknown-answer limit) with webhook retries, many numbers, concurrent requests, or fresh wamids; message loops with another business's auto-responder (WhatsApp Business auto-replies, 'away' messages that do not match the auto-reply regex); echoing attacker text; the project lookup (_project_for_text / _project_from_template_message LIKE query with '%' or '_' wildcards or huge strings); suppression bypass (suppressed number, STOP typed in other casing/languages like 'band karo', 'unsubscribe'); a STOP typed while NOT in a demo; the 'paused' kill switch ordering; test mode leaks; PII leaks in logs/events/handoffs/owner alerts; unbounded table growth (demo_seen, demo_sessions, agent_activity, handoffs) by a flood; owner-alert spam; what happens when WHATSAPP credentials are missing; whether any exception can escape into the webhook and cause a 500 + retry storm; and whether the new code can break the OLD owner approval path (OK/NO/STOP ALL/RESUME) in any way. Report only reproducible issues.` },
  { key: 'correctness', prompt: `You are a senior backend engineer reviewing for correctness, concurrency and data integrity. ${CONTEXT}
YOUR LENS: the state machine and the database. Check every transition in _on_session_message / _advance / _finish / start_session; session lookup (_active_session uses status='active' and updated_at within 23 h); two workers handling two messages of the same session at the same moment (SQLite, no row locks: can a double-advance, a duplicate question or a skipped step happen? is the DemoSeen insert enough?); a webhook batch with several messages of one lead in one POST; the order in which messages are sent vs state saved (what if the provider call fails after state advanced, needs_resend); SQLAlchemy session hygiene after db.rollback() inside the helpers (objects expired? detached session objects used after rollback?); the interplay between record_inbound's own commit/rollback and the demo hook; option matching (match_option: digits, exact, loose substring: ambiguous labels such as '3 BHK' vs '4 BHK', 'Another time' vs 'time', 'Not sure yet'); typed vs tapped answers; visit_slots date maths in IST (today is a Saturday/Sunday/Monday, month/year boundaries) and the frozen '_slots'; the 24 h window maths (SESSION_HOURS=23, ISO string comparisons); the caps queries (sum of msgs_sent) ; the owner path (after_owner_message: outcome values from apply_owner_command, duplicate handling, _mark_owner_row_processed, owner-run sessions and button replies from the owner); migrations (schema.sql CREATE IF NOT EXISTS + models; will migrate.py create the tables on an EXISTING DB?); unicode/emoji/very long inputs; None/empty fields in webhook messages. Also confirm the 32 tests really test what their names claim (find a test that would still pass if the feature were broken). Report only reproducible defects with the failing scenario.` },
  { key: 'conversation', prompt: `You are a conversation designer and WhatsApp-policy reviewer, and you also play the reader: a busy, non-technical real-estate developer in Gujarat who received a marketing video from an unknown software company and tapped "Yes, send the demo". ${CONTEXT}
YOUR LENS: read every string in TEXTS and the flow in services/demo_responder.py (and the question/button builders). Judge: is each message short, clear and in plain English a second-language reader follows; does the intro disclose that this is an automatic demo and name who we are; is the opt-out obvious (STOP/PERSON) and honoured (what exactly happens after STOP, after 'No, thanks', after 'Yes, contact me'); are there unsupported claims or wording that over-promises ('A person ... will message you here soon' - when? during business hours only?); is anything confusing (sample vs real: 'SAMPLE BUYER' card, 'Status: HOT', 'Nothing was booked'); does the flow feel too long or salesy; what if the lead is NOT an English reader; what happens at night; are button titles within WhatsApp limits (title <= 20 chars, <= 3 buttons, body <= 1024) in all four projects of demo_projects.json and for every step; does the numbered-text fallback read well; would anything here embarrass IV Infotech or violate Meta's business messaging policy (24 h window, opt-in, no misleading content, quality-rating risk: e.g. a lead who blocks/reports after the flow); the handling of voice notes/images/emoji replies; and what the owner receives (alerts text). Propose exact replacement wording where you find a problem. Also list anything the flow should do that it does not (e.g. a 'What is this?' answer, a Gujarati/Hindi 'bhasha' option, business-hours note) but only if it is important.` },
]
const results = await parallel(lenses.map(l => () => agent(l.prompt, { label: 'review:' + l.key, phase: 'Review', schema: FINDING })))
return lenses.map((l, i) => ({ lens: l.key, result: results[i] }))
