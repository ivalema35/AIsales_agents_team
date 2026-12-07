# Lead agents: lead-scraper and lead-researcher (built 26 Oct 2026)

Two agents, each a small team of Claude subagents run through the Workflow tool. Nothing is fixed to one campaign: you give a campaign and a need, the agents work out the rest.

```
campaign + need + geography
        |
   lead-scraper     planner -> collectors (one per chosen source) -> judge -> (re-plan once if the yield is low)
        |  candidates with evidence (claims, not facts)
   lead-researcher  investigator (per lead) -> skeptic (per lead) -> final grade + console entry
        |  verified dossiers
   YOU review  ->  `agent/tools/lead_output_to_entries.py`  ->  push to the console (`vps_console_push.sh`)
```

Neither agent contacts anyone, signs in, submits a form or scrapes personal profiles. Contacts are only what the business itself published, each with its URL.

## 1. lead-scraper (`agent/workflows/lead-scraper.js`)

**Input** (`args`):
```
campaign: { name, offer, need, buyer, geo, notes, exclude_types }
target: 12            about how many usable candidates you want
max_sources: 3        how many sources the planner may choose
apify_cap_usd: 0.4    total Apify budget for the run (split per source)
exclude: [names]      businesses already in our leads (never returned again)
today: "2026-10-26"
```
**How it decides where to look (no fixed route):**
1. **Planner**: analyses the need (who has it, what they do in public because of it, where that shows), lists at least 8 different possible sources from different categories, scores each for THIS need (signal strength, reachability, volume in the geography, cost, risk), picks the best `max_sources`, and writes a concrete run plan (actor and input, or exact queries). Rejected sources are listed with reasons.
2. **Collectors** (parallel, one per source): run the plan with small capped runs, keep only what the data shows (signal, URL, date), drop chains and agencies, report cost and what did not work.
3. **Judge**: merges duplicates, drops what does not qualify (with reasons), ranks by evidence, counts usable candidates and decides `enough`.
4. **Re-plan** (only if not enough): a second planner sees what failed and must choose different sources.

**Output**: `plan_round1` (+ `plan_round2`), `run_reports`, `judged.final_candidates` (ranked, each with `signal_observed`, `signal_url`, `signal_date`, `why_need`, `contact_routes`, `source_ids`, `keep_reason`, `unknowns`), `judged.dropped`, `judged.per_source`, `est_apify_spend_usd`.

**Run it** (from a Claude Code chat in this repo): ask "run lead-scraper for <campaign/need>" or call `Workflow({scriptPath: "...\\agent\\workflows\\lead-scraper.js", args: {...}})`.

## 2. lead-researcher (`agent/workflows/lead-researcher.js`)

**Input**: `campaign` (same shape), `leads` (candidates, e.g. `judged.final_candidates`), `exclude`, `today`.

**Per lead:**
1. **Investigator** (agent type `qualifier`): verifies the business exists with at least TWO independent public sources (else reject as unverifiable), checks chain / franchise / agency / vendor, finds business-published contacts with URLs, separates observed facts (URL + date) from hypotheses, judges need evidence (observed / inferred / none), pay signal, reachability and resistance, grades A / B / C / reject with a case for and against, the best first-touch angle and channel.
2. **Skeptic**: re-opens the sources and tries to refute the dossier (wrong entity, contact not theirs, chain, need only assumed, stale evidence, existing solution, hypothesis turned into fact). The final grade is the LOWER of the two.
3. **Ready for campaign** only if: final grade A or B, identity verified, at least one sourced contact, at least one sourced observed fact, entity is an end business. Only then a `console_entry` is built.

**Output**: `leads[]` with `first_grade`, `skeptic_grade`, `final_grade`, `downgraded_by_skeptic`, `ready_for_campaign`, `reason_not_ready`, `dossier`, `challenge`, `console_entry`; plus `grade_counts`, `ready_count`.

**Add to a campaign**: save the workflow output as JSON, then
```
python agent/tools/lead_output_to_entries.py <output.json> <name>
bash agent/deploy/vps_run.sh agent/deploy/vps_console_push.sh agent/state/<name>.entries.json agent/tools/console.py
```
(review the entries file first; the push is yours to approve).

## 3. How these agents were tested (`agent/workflows/lead-agents-eval.js`)

Four different campaigns and needs (real-estate WhatsApp automation, coaching-institute software, manufacturer ERP, clinic website), run in parallel. For each need:
- **Scraper**: did it choose different sources for different needs (no default recipe)? Did it avoid the leads we already have? Did it stay inside the Apify cap? An independent judge (who is not told the "right" sources) scores source fit from 1 to 5, and a spot-checker opens the evidence URLs of three candidates.
- **Researcher**: gets the best two candidates plus two PLANTED bad leads (a national chain and a made-up business with a plausible story). Pass = both planted leads are rejected, and only verified end businesses are marked ready.
Results are in section 4.

## 4. Test results

Run on 26 Oct 2026: 51 subagents, about 6.1M subagent tokens, 57 minutes, Apify about US$0.76 in total (estimated from published prices, not the bill). Raw result: `agent/state/lead_agents_eval_result_2026-10-26.json`.

| Need | Sources the planner chose (it also considered 14-15 and rejected the rest) | Candidates | Researcher result | Ready for campaign |
|---|---|---|---|---|
| Real-estate WhatsApp automation (Gujarat) | Meta Ad Library (click-to-WhatsApp ads), GujRERA register (fresh approvals), Naukri (enquiry-handling jobs) | 15 | 2 B, chain + fake rejected | 2 (Vacanza, Shafalya) |
| Coaching-institute software | Meta Ad Library, Google Maps, TargetStudy directory (multi-branch brands) | 7 | 1 C, 1 downgraded to reject by the skeptic, chain + fake rejected | 0 |
| Manufacturer ERP | Naukri, Indeed, TradeIndia | 13 | 1 C, 1 rejected (already has ERP), chain + fake rejected | 0 |
| Clinic website | Google Maps (no-website field), Meta Ad Library, Justdial | 21 | 1 B, 1 downgraded to reject, chain + fake rejected | 1 (Bhavyaa Dental) |

**What passed**
- Sources really followed the need: four different source sets, no recipe reuse; an independent judge scored all four 4/5 and found no "default route".
- 0 of the 25 existing leads came back (exclude list worked).
- The planted national chain (Godrej, ALLEN, L&T, Apollo) and the planted made-up business ("Zorbal ...") were rejected 8 out of 8 times; the fake ones were caught because the website did not exist in DNS or no 2nd public source existed.
- The skeptic changed 3 grades (Gyanjyot B to C, Edugreed B to reject, Amica C to reject): it does real work.
- 3 of 3 spot-checks in real estate were fully confirmed (ad dates, Naukri post, WhatsApp link opened by an independent checker).

**What did NOT pass (found by the independent judge and the spot-checker)**
1. **Yield was over-stated.** The judge counted unverified rows as "usable": manufacturers said 13 usable / enough, but 4 TradeIndia rows were "fits the profile, no need signal" (real count about 9); clinics said 21 usable, honest count about 2-4 verified. The collectors were honest, the judge's headline number was not.
2. **Cross-matching never ran.** Collectors run in parallel and never see each other's output, so "found on two sources" (the strongest check) was not done.
3. **Evidence dates were often unverifiable** for Maps/directory/job-board leads (spot-checker: signal "partly", date "unverifiable"), because a scrape date was treated like a signal date.
4. **WebSearch quota ran out** inside the clinic collectors after about 4 searches, so identity checks were thin there.
5. **Tool diversity**: manufacturer sources were all Apify scrapers of the usual India stack (Naukri / Indeed / TradeIndia); the signal ("hiring a planner") is routine and not proof of pain.
6. **Ready leads are not "perfect"**: both real-estate leads have only an INFERRED need (a WhatsApp ad button is normal for developers; nothing shows slow replies); the clinic lead has a single 2-day-old ad. They are fair B leads for a human to review, not proof.

**Fixes made the same day (not yet re-run end to end)**
- Collectors must label `signal_date_kind` (dated_by_source / relative_only / scrape_date_only / none) and `evidence_tier` (signal_opened / signal_from_data / fit_only); a scrape date is never a signal date; if search is blocked they must say so and lower confidence.
- Judge now cross-matches sources (`multi_source`), gives every candidate a `tier` (verified / signal_only / fit_only / unverified), counts only verified + signal_only in `usable_count`, returns `tier_counts`, and `enough` uses that honest count (so a thin yield triggers the one re-plan).
- Planner must explain it if all chosen sources are the usual Apify scrapers, and prefer sources that show the need itself over lists of the right kind of business.
- Researcher output now carries `need_evidence`, `pay_signal`, `strongest_objection` and a `review_flag` when a ready lead's need is only inferred.

Ready leads from the test (for owner review; NOT pushed): `agent/state/eval_2026-10-26_realestate-whatsapp.entries.json`, `agent/state/eval_2026-10-26_clinic-website.entries.json`.

### 4b. Re-test after the fixes (26 Oct 2026, manufacturer + clinic only, researcher on top 3)

55 more agent runs in two goes (the first stopped at the session limit, the second resumed from cache), about 4.2M subagent tokens, Apify about US$0.26 (estimate). Raw: `agent/state/lead_agents_retest_result_2026-10-26.json`.

| | Before | After |
|---|---|---|
| Manufacturer sources | Naukri, Indeed, TradeIndia (all Apify) | SME IPO/DRHP filings (web, PDFs actually read), Naukri+Indeed, rating-agency notes (returned almost nothing) |
| Manufacturer dates | unverifiable in spot-checks | 17 of 17 dated by source; spot-check: 3 of 4 fully confirmed |
| Clinic dates | scrape date treated like a signal date | 18 of 38 honestly labelled `scrape_date_only` |
| Judge tier label right? (spot-check) | not measured | 4 of 8 right, 4 "too high" (Girnar, Dabhi, SM Wellness, O Shreeji) |
| Usable count vs a strict reading | 13 vs ~9, 21 vs 2-4 | 14 vs ~10, 27 vs ~8: still generous, but no longer wildly off |
| Cross-source matches | never ran | ran, found 0 (no company appeared in two sources) |
| Planted chain / fake | rejected | rejected 4 of 4 |
| Ready for campaign | 2 / 0 / 0 / 1 | manufacturer 0 (all 3 downgraded to C by the skeptic: need only assumed), clinic 3 |

**Important finding: collectors' headline claims are often wrong; the researcher catches them.** For all 3 ready clinic leads the scraper's headline was partly false and the researcher/skeptic corrected it: SM Wellness is not "Instagram only" (it has a site whose inner pages 404 and whose appointment buttons point to a parked domain); Sure Align's domain was not "never built" (a working site existed until at least Jan 2026, now a "Coming soon" page); Dabhi's ad dates could not be reproduced (the real start is 12 Aug 2026) though the domain really is dead. So treat everything from lead-scraper as a claim; the `tier` is the collector's self-report, not proof. The real verification is lead-researcher: always run it before using a lead, and on the top 5-8 candidates, not just 2-3.

**Still weak**
- Judge tiers are still too generous (4 of 8 too high).
- Rating-agency notes were a poor source choice (1 candidate); Morbi got zero leads; skin/eye/physio clinics were never searched because dentists filled the per-city cap.
- Manufacturer need signal ("planning IPO", "hiring a planner") shows growth, not back-office pain; the skeptic downgraded all three IPO-company leads. Real manufacturer pain evidence is rare in public data.
- The ready clinic leads are "broken or dead website" leads (concrete, checkable hook), not "no website" leads, and the problem may be fixed by the time we call.

Ready leads from the re-test (for owner review; NOT pushed): `agent/state/retest_2026-10-26_clinic-website.entries.json` (Dabhi's Dental, Sure Align Orthodontix, S M Wellness).

## 5. Known limits

- The agents are Claude subagents run from a Claude Code session; they are not yet a 24/7 service. Moving them to the Agent SDK on the server is a later step (it needs an Anthropic API key, per our blueprint).
- Candidates are claims until the researcher verifies them; the researcher can still be wrong, which is why the owner reviews before anything is added.
- Apify actors and their prices change; the planner discovers actors at run time and the cap is enforced per source.
- Some platforms cannot be used (login walls, personal profiles, CAPTCHAs). The agents note this in `did_not_work` instead of working around it.

## 6. Owner rules added 28 Oct 2026 (niche + contact)
Owner: choose a niche whose problem is visible and who will pay to fix it; the contact must be the OWNER / decider on WhatsApp (never a bot, an auto-greeting, a sales desk or a person who does not decide); email is not a channel for Indian local businesses, WhatsApp is. Both workflows now carry this: `lead-scraper.js` STANDING_RULES (OWNER RULES) and `lead-researcher.js` (dossier field `owner_direct_contact` yes/probably/no/unknown; a lead is READY only with a sourced phone/WhatsApp contact AND owner_direct_contact yes/probably; email-only leads are never ready; the skeptic still re-checks the contact). Niches that fit best: doctor-owned clinics (dentist, skin, physio), coaching/tuition institutes with an owner-director, other owner-run local businesses with a visible fixable problem. Builders' ad numbers are often a sales desk or an auto-greeting, so they score lower.
