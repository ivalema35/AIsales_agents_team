# agent/prompts

Prompts we reuse with outside research tools (Gemini Deep Research etc.).

| File | What it is |
|---|---|
| `gemini_intent_leads_BASE_original.md` | The owner's original Gemini prompt ("Find clients who already need your service", AI automation clients in India). Kept UNCHANGED. It found Nexus360 / Sridhar Patnaik (14 Oct 2026); a personal WhatsApp message built from that output got a positive reply on 20 Oct 2026 (1 sent, 1 reply; n=1). |
| `gemini_intent_leads_campaign1_realestate_v1.md` | The same recipe adapted for campaign 1 (AI WhatsApp automation for real-estate builders / brokers, Gujarat first): intent signals, REAL OWNER + confidence label, business-published contact only, the lead's own words quoted, dedupe list. v1, 2026-10-21. |

Rules: outputs are re-verified by us before any message; nothing is sent automatically; contacts and the raw Gemini outputs stay in `agent/state/` (git-ignored), never in this folder.
Example raw output + the video of the Sridhar case: `agent/state/side_leads/nexus360_origin/`.
