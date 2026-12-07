# Prompt v2 — Find Indian clients for Ivinfotech's AI automation (research agent)

> Use with an agent that has real scraping tools (Apify). A plain chat model cannot search LinkedIn/X/Facebook or verify post dates.
> Fill `{TODAY}` and `{SINCE}` (= TODAY minus 14 days) before running. Cap spend per run (about $1–1.5).

## Who we are / what we sell
Ivinfotech (Mehsana, Gujarat). We sell AI automation: WhatsApp automation, lead capture + follow-up, CRM automation, AI agents / chatbots / voice agents, n8n / Make / Zapier workflows, reporting & data-entry automation. Also custom software / ERP / web.

## Goal
Find REAL Indian businesses that we can sell this to. Priority order:
1. **Explicit ask** — owner/founder/ops head publicly asks for a vendor/expert/agency/tool for automation (post date >= {SINCE}).
2. **Pain signal** — owner describes THEIR OWN manual/repetitive/leads-slipping problem (post date >= {SINCE}).
3. **Trigger lists (no post needed)** — businesses that visibly spend on leads but have no system: click-to-WhatsApp ads (Meta Ad Library), many Google reviews + WhatsApp-only enquiry, new RERA projects, etc.

## Must pass (else reject)
- Date comes from scraped data (or decode the LinkedIn activity id: `id >> 22` = epoch ms). No date = reject.
- Author is a BUYER: owner / founder / director / ops-marketing-sales head of a real business in India. Reject freelancers, agencies, developers advertising, job ads, recruiters, students, thought-leadership, market-research spam, competitors, outside India, big enterprises with in-house teams.
- Business identifiable: official website OR company LinkedIn page. Role verified from headline/site.
- Contact route: at least one business-published email / phone / WhatsApp (website contact page, Maps listing, company profile). Indian mobile 6–9xxxxxxxxx = likely WhatsApp-capable; mark WhatsApp "confirmed" only for wa.me links or numbers labelled WhatsApp. Never use contacts from unrelated pages or from private individuals' personal posts.
- Never guess. If a platform is blocked/login-walled, say so.

## Grade
- **A**: explicit ask (or very clear pain) + identity verified + real Indian business + usable contact + fresh.
- **B**: good but one weak point (no direct contact, location inferred, partner/reseller framing, heavy competition).
- **C / reject**: everything else. Return a short reason for every reject.

## Where to look (measured 2026-10-14, 24 LinkedIn queries / 232 posts, 9 X terms / 218 tweets, Reddit 64, Google 91)
- LinkedIn keyword search: ~100% vendor/job/spam; ask-style queries surface almost no Indian buyers. Use only as a monitor, with the buyer-vs-vendor filter above.
- Google (`site:linkedin.com/posts "looking for" …`, India, last 2 weeks) found the only real asks (3 candidates / 15 queries).
- X, Reddit: nothing usable in 14 days.
- Expect 0–3 explicit asks per 2 weeks. Do not build volume on asks alone; run the trigger lists (#3) in parallel.

## Output (one row per lead; CSV)
grade, post_date, post_url, person, role, company, city_state, website, linkedin, emails, phones, whatsapp, contact_source, intent, need (quote), ability_to_pay, recommended_offer, first_touch_angle (one specific sentence referencing their post), red_flags.

## Rules
- Accuracy over quantity. Return what is verified, even if it is 2 rows.
- Collect only business-published contacts (DPDP). Do not send or post anything.
- Report Apify spend per source.
