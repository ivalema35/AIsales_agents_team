export const meta = {
  name: 'campaign-lead-research',
  description: 'AI automation / Gujarat real estate: 3 scouts find evidence-backed leads, qualifiers grade them, a skeptic challenges every A. Read-only, contacts nobody.',
  phases: [
    { title: 'Discover', detail: '3 scouts: GujRERA, Meta Ad Library, Google Maps' },
    { title: 'Qualify', detail: 'one qualifier per top candidate, skeptic on every A' },
  ],
}

const TODAY = args.today
const CAMPAIGN = 'AI automation for real estate developers and brokers in Gujarat (Ahmedabad, Gandhinagar, Surat, Vadodara, Rajkot)'

const CANDIDATES = {
  type: 'object',
  properties: {
    candidates: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          business: { type: 'string' },
          city: { type: 'string' },
          what_they_do: { type: 'string' },
          website: { type: 'string' },
          evidence: { type: 'string', description: 'what was observed, as a fact, with the date taken from the data' },
          evidence_url: { type: 'string' },
          evidence_date: { type: 'string' },
          why_need: { type: 'string' },
          ability_to_pay: { type: 'string' },
          contact_routes: { type: 'string', description: 'business-published contacts only, each with its source URL' },
          confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
          unknowns: { type: 'string' },
        },
        required: ['business', 'city', 'evidence', 'evidence_url', 'why_need', 'confidence'],
      },
    },
    apify_spend_usd: { type: 'number' },
    did_not_work: { type: 'string' },
  },
  required: ['candidates'],
}

const QUALIFIED = {
  type: 'object',
  properties: {
    business: { type: 'string' },
    identity_verified: { type: 'boolean' },
    chain_franchise_or_agency: { type: 'boolean' },
    decision_maker: { type: 'string' },
    size_cues: { type: 'string' },
    contacts: {
      type: 'array',
      items: {
        type: 'object',
        properties: { kind: { type: 'string' }, value: { type: 'string' }, source_url: { type: 'string' }, note: { type: 'string' } },
        required: ['kind', 'value', 'source_url'],
      },
    },
    observed_facts: { type: 'array', items: { type: 'string' } },
    hypotheses: { type: 'array', items: { type: 'string' } },
    ability_to_pay: { type: 'string' },
    resistance: { type: 'string' },
    grade: { type: 'string', enum: ['A', 'B', 'C', 'reject'] },
    case_for: { type: 'string' },
    case_against: { type: 'string' },
    best_angle: { type: 'string' },
    best_channel: { type: 'string' },
  },
  required: ['business', 'grade', 'case_for', 'case_against', 'contacts', 'observed_facts'],
}

const COMMON = `Today is ${TODAY}. Campaign: ${CAMPAIGN}. We sell AI automation: an instant WhatsApp first reply with brochure and site-visit booking, lead qualification, follow-ups and one lead board. Goal of this round: evidence-backed leads that TRULY need it (enquiries arrive but nobody answers fast, or they pay for enquiries). You are read-only: contact NOBODY, post nothing, sign up for nothing. Evidence dates must come from the data, never guessed. Reject national chains/franchises, agencies/freelancers/competitors, non-Gujarat, stale items (older than 90 days), and anything with no business-published way to reach them. Contacts: only business-published ones, each with its source URL; never guess an email; do not scrape LinkedIn/X profiles. Return at most 8 strong candidates, fewer if the signal is weak - never pad. Keep the personal data you return to the minimum needed. Tell us what you tried that did NOT work.`

const SCOUTS = [
  {
    key: 'gujrera',
    prompt: `${COMMON}
YOUR SOURCE: GujRERA (statutory register, public, no login). Find developers/promoters whose project was newly registered in the last ~60 days (a fresh launch means a wave of enquiries), prefer small and mid-size local developers. Known endpoints (undocumented, may change; use curl -k --tlsv1.2 because python ssl fails): POST https://gujrera.gujarat.gov.in/project_reg/public/filter-details (JSON with startDate, endDate, startWith, dataSize), GET https://gujrera.gujarat.gov.in/project_reg/public/alldatabyprojectid/{id}, .../project-list-bypromoterid/{promoterId}, .../getproject-details/{id}. About 21 applications per week statewide. For each promising promoter then check, with WebSearch/WebFetch, their own site/Facebook/Instagram/Google Maps listing: do they run ads, how do people reach them (WhatsApp/phone only?), any sign of a chatbot or booking flow. Promoter phone/email in the register are public statutory data but still personal: include only what a candidate really needs, with the register URL as source. Apify budget: up to US$3 (try free curl/WebFetch first).`,
  },
  {
    key: 'meta-ads',
    prompt: `${COMMON}
YOUR SOURCE: Meta Ad Library. Find real estate developers/brokers in Gujarat that run ACTIVE ads whose call to action sends people to WhatsApp (click-to-WhatsApp) or whose ads push 'call/WhatsApp us'. Someone paying per enquiry loses money on every slow reply: that is the strongest signal. Use a capped Apify actor for the Meta Ad Library (search the Apify store; run small first, e.g. a few queries like 'flats in Ahmedabad', 'villa Gandhinagar', 'plots Surat', 'shop Vadodara', 'RERA Rajkot'). Record the ad start date and ad count from the data. Then look at their site/Maps/Instagram: how do enquiries reach them, do they already have a bot or CRM form. Apify budget: up to US$3 in total.`,
  },
  {
    key: 'gmaps',
    prompt: `${COMMON}
YOUR SOURCE: Google Maps. Find real estate developers/brokers/consultants in Ahmedabad, Gandhinagar, Surat, Vadodara and Rajkot with real signs of heavy enquiry flow AND slow handling: many reviews, and reviews (with dates) complaining about no reply, late callbacks or unreachable staff. Use a capped Apify Google Maps scraper (small runs, e.g. 20-40 places per city to start, reviews enabled for the most promising ones) and WebSearch. Quote the review text only as far as needed, with date and Maps URL. Reject if the complaints are old or the business is a chain/franchise. Apify budget: up to US$3 in total.`,
  },
]

phase('Discover')
const scoutResults = await parallel(SCOUTS.map(s => () =>
  agent(s.prompt, { label: 'scout:' + s.key, phase: 'Discover', agentType: 'scout', schema: CANDIDATES })
    .then(r => (r ? { key: s.key, ...r } : null))
))
const okScouts = scoutResults.filter(Boolean)
log('scouts finished: ' + okScouts.map(r => r.key + '=' + r.candidates.length + ' (Apify ~$' + (r.apify_spend_usd ?? '?') + ')').join(', '))

// Barrier is justified: the same business can show up in several sources and that overlap is itself a strong signal.
const norm = n => String(n || '').toLowerCase().replace(/\b(pvt|ltd|private|limited|llp|and)\b/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim()
const merged = []
for (const r of okScouts) {
  for (const c of r.candidates) {
    const k = norm(c.business)
    if (!k) continue
    let hit = merged.find(m => m.key === k || m.key.includes(k) || k.includes(m.key))
    if (!hit) { hit = { key: k, business: c.business, city: c.city, sources: [], items: [] }; merged.push(hit) }
    hit.sources.push(r.key)
    hit.items.push(c)
  }
}
const CONF = { high: 2, medium: 1, low: 0 }
for (const m of merged) {
  m.sourceCount = new Set(m.sources).size
  m.score = m.sourceCount * 3 + Math.max(...m.items.map(i => CONF[i.confidence] ?? 0)) + (m.items.some(i => i.contact_routes) ? 1 : 0)
}
merged.sort((a, b) => b.score - a.score)
const TOP = merged.slice(0, 10)
log('merged ' + merged.length + ' unique candidates; qualifying the top ' + TOP.length + (merged.length > TOP.length ? ' (dropped ' + (merged.length - TOP.length) + ' lower-scored)' : ''))

phase('Qualify')
const briefOf = m => JSON.stringify({ business: m.business, city: m.city, found_in: [...new Set(m.sources)], scout_findings: m.items }, null, 1)
const qualified = await pipeline(
  TOP,
  m => agent(`${COMMON}\nYou are qualifying ONE lead for this campaign. Scout findings (treat as claims to verify, not facts):\n${briefOf(m)}\nInvestigate it for real as your instructions say and grade A/B/C/reject.`,
    { label: 'qualify:' + m.business.slice(0, 28), phase: 'Qualify', agentType: 'qualifier', schema: QUALIFIED }),
  (q, m) => {
    if (!q || q.grade !== 'A') return q ? { ...q, challenged: false } : null
    return agent(`${COMMON}\nCHALLENGE MODE. Another qualifier graded this lead A. Try hard to refute it: is the pay signal real, is the number theirs, is it a chain, is the need only assumed? Default to a lower grade when evidence is thin. Return your own full assessment and grade.\nScout findings:\n${briefOf(m)}\nTheir assessment:\n${JSON.stringify(q, null, 1)}`,
      { label: 'challenge:' + m.business.slice(0, 26), phase: 'Qualify', agentType: 'qualifier', schema: QUALIFIED })
      .then(c => (c ? { ...c, challenged: true, first_grade: 'A', grade: c.grade } : { ...q, challenged: false, note: 'challenge failed, grade unconfirmed' }))
  },
)
const RANK = { A: 0, B: 1, C: 2, reject: 3 }
const leads = qualified.filter(Boolean).sort((a, b) => (RANK[a.grade] ?? 9) - (RANK[b.grade] ?? 9))
const bySource = Object.fromEntries(TOP.map(m => [norm(m.business), [...new Set(m.sources)]]))
return {
  leads: leads.map(l => ({ ...l, found_in: bySource[norm(l.business)] || [] })),
  scouts: okScouts.map(r => ({ source: r.key, found: r.candidates.length, apify_spend_usd: r.apify_spend_usd, did_not_work: r.did_not_work })),
  scout_failures: scoutResults.filter(r => !r).length,
  candidates_total: merged.length,
  qualified: TOP.length,
}