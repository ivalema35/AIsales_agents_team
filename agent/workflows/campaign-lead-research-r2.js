export const meta = {
  name: 'campaign-lead-research-r2',
  description: 'Campaign 1 round 2 (AI automation / Gujarat real estate): free-source scouts (GujRERA x2, Meta Ad Library in the browser, web search x2, re-check of the earlier pool), qualifiers, skeptic on every A, top-up round if thin. Read-only, contacts nobody, no Apify.',
  phases: [
    { title: 'Discover', detail: '6 scouts, free sources only (Apify limit is exhausted)' },
    { title: 'Qualify', detail: 'one qualifier per top candidate, skeptic on every A' },
    { title: 'Top-up', detail: 'only if fewer than the target of usable B+ leads with an email route' },
  ],
}

const TODAY = args.today
const EXCLUDE = args.exclude || []
const POOL = args.pool || []
const TARGET_GOOD = args.target_good || 8
const CAMPAIGN = 'AI automation for real estate developers and brokers in Gujarat (Ahmedabad, Gandhinagar, Surat, Vadodara, Rajkot first; other Gujarat towns such as Mehsana, Anand, Bhavnagar, Jamnagar, Nadiad are allowed)'

const CANDIDATES = {
  type: 'object',
  properties: {
    candidates: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          business: { type: 'string' },
          project: { type: 'string' },
          city: { type: 'string' },
          what_they_do: { type: 'string' },
          website: { type: 'string' },
          evidence: { type: 'string', description: 'what was observed, as a fact, with the date taken from the data' },
          evidence_url: { type: 'string' },
          evidence_date: { type: 'string' },
          ad_language: { type: 'string', description: 'language of their own marketing: English, Gujarati, Hindi, mixed, unknown' },
          why_need: { type: 'string' },
          ability_to_pay: { type: 'string' },
          contact_routes: { type: 'string', description: 'business-published contacts only, each with its source URL. Say clearly whether a business EMAIL is published.' },
          email_published: { type: 'boolean' },
          confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
          unknowns: { type: 'string' },
        },
        required: ['business', 'city', 'evidence', 'evidence_url', 'why_need', 'confidence'],
      },
    },
    did_not_work: { type: 'string' },
    sources_used: { type: 'string' },
  },
  required: ['candidates'],
}

const QUALIFIED = {
  type: 'object',
  properties: {
    business: { type: 'string' },
    project: { type: 'string' },
    city: { type: 'string' },
    website: { type: 'string' },
    identity_verified: { type: 'boolean' },
    chain_franchise_or_agency: { type: 'boolean' },
    decision_maker: { type: 'string' },
    size_cues: { type: 'string' },
    contacts: {
      type: 'array',
      items: {
        type: 'object',
        properties: { kind: { type: 'string', description: 'email | phone | whatsapp | website | facebook | instagram' }, value: { type: 'string' }, source_url: { type: 'string' }, note: { type: 'string' } },
        required: ['kind', 'value', 'source_url'],
      },
    },
    observed_facts: { type: 'array', items: { type: 'string' } },
    hypotheses: { type: 'array', items: { type: 'string' } },
    language: { type: 'string', enum: ['en', 'gu', 'hi', 'mixed', 'unknown'] },
    language_note: { type: 'string', description: 'evidence for the language, e.g. their own ads are English' },
    ability_to_pay: { type: 'string' },
    resistance: { type: 'string' },
    hunger_score: { type: 'integer', description: '0-10 per the rubric in the prompt; the reasons must add up to it' },
    hunger_tier: { type: 'string', enum: ['Hungry', 'Warm', 'Cold'] },
    hunger_reasons: { type: 'array', items: { type: 'string' }, description: 'each line starts with +N or -N' },
    gaps: { type: 'array', items: { type: 'string' }, description: 'what we could not verify' },
    grade: { type: 'string', enum: ['A', 'B', 'C', 'reject'] },
    case_for: { type: 'string' },
    case_against: { type: 'string' },
    best_angle: { type: 'string' },
    best_channel: { type: 'string' },
  },
  required: ['business', 'grade', 'case_for', 'case_against', 'contacts', 'observed_facts', 'hunger_score', 'language'],
}

const RUBRIC = `Hunger rubric (0-10, public evidence only): spend now 0-3 (live paid ads / fresh launch), urgency 0-2 (new project, launch soon, festive season), funnel gap 0-2 (phone/WhatsApp only, no instant reply or booking flow, several entry doors), can pay 0-2, reachable 0-1 (a business-published email or a WhatsApp/phone they publish for enquiries), resistance -0..-3 (already has an in-house CRM, a bot, an agency, or positions against bots). Hungry >= 7, Warm 5-6, Cold <= 4. Each reason line starts with +N or -N and the lines must add up to the score.`

const norm = n => String(n || '').toLowerCase().replace(/\([^)]*\)/g, ' ').replace(/\b(pvt|ltd|private|limited|llp|and|the|group|realty|developers?|builders?|infra|infrastructure|infraspace|buildcon|constructions?|enterprise|real estate|properties|property|corporation|corp)\b/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim()
const excludeKeys = EXCLUDE.map(norm).filter(k => k.length >= 4)
const isExcluded = name => { const k = norm(name); return !!k && excludeKeys.some(e => e === k || (e.length >= 6 && k.includes(e)) || (k.length >= 6 && e.includes(k))) }

const COMMON = `Today is ${TODAY}. Campaign: ${CAMPAIGN}. We sell AI automation: an instant WhatsApp first reply with brochure, 3 qualifying questions and a site-visit slot, follow-ups and one lead board. This is ROUND 2 of the campaign: round 1 already picked 10 leads. Goal now: MORE evidence-backed leads that truly need it (enquiries arrive but are answered slowly, or they pay for enquiries) AND that we can reach by a BUSINESS-PUBLISHED EMAIL (our first touch is email: cold WhatsApp templates to ad numbers failed in round 1 with Meta codes 131049/131026), or at least a published phone/WhatsApp for a human call.
You are read-only: contact NOBODY, post nothing, sign up for nothing, submit no form, never pretend to be a buyer. Evidence dates must come from the data, never guessed. Reject national or listed chains, large developers with obvious in-house CRM/teams, agencies/freelancers/competitors, non-Gujarat, stale evidence (older than 90 days), and anything with no business-published way to reach them. Contacts: only business-published ones, each with its source URL; never guess an email; do not scrape LinkedIn/X profiles. Do NOT use Apify (the monthly limit is exhausted): use curl, WebSearch, WebFetch and, where your brief says so, the built-in browser. Return at most 8 strong candidates, fewer if the signal is weak - never pad. Keep personal data to the minimum needed. Tell us what you tried that did NOT work.
ALREADY IN THE CAMPAIGN - do NOT return these or any alias of them: ${EXCLUDE.join('; ')}.
Browser rule (only when your brief allows the built-in browser): load the tools with ToolSearch ("select:mcp__Claude_Browser__tabs_create,mcp__Claude_Browser__navigate,mcp__Claude_Browser__get_page_text,mcp__Claude_Browser__read_page,mcp__Claude_Browser__tabs_close,mcp__Claude_Browser__find"), open YOUR OWN tab with tabs_create, always pass your tabId, never touch other tabs, and close your tab when finished.`

const GUJRERA_FACTS = `GujRERA public API facts (undocumented, may change; use curl -k --tlsv1.2 because python ssl fails; no login): POST https://gujrera.gujarat.gov.in/project_reg/public/filter-details (JSON with startDate, endDate, startWith, dataSize) filters by APPLICATION date; the per-project endpoints need the projectRegId (31xxx-32xxx), not the projectId; GET .../public/alldatabyprojectid/{projectRegId} returns promoterId, approvedDate (the real registration date) and masked contacts; also .../project-list-bypromoterid/{promoterId}. About 130 projects were registered in the five big cities between 2026-08-15 and 2026-10-14 and only ~7 of 159 fresh promoters used a business email domain (150 were gmail). The file agent/state/leads/round3_rera_contacts.csv (C:\\Users\\Administrator\\Desktop\\AISales_agent_team\\agent\\state\\leads\\round3_rera_contacts.csv) lists 25 promoters already pulled earlier: treat them as seen (re-open one only if it has its own domain). Promoter phone/email in the register are public statutory data but still personal: include only what a candidate really needs, with the register URL as source. For each promising promoter go on with WebSearch/WebFetch: their own site, Facebook/Instagram page, Google Maps listing: do they run ads, how do enquiries reach them (WhatsApp/phone only?), any chatbot or booking flow, is an email published.`

const SCOUTS = [
  { key: 'pool-recheck', phase: 'Discover', prompt: `${COMMON}
YOUR BRIEF: re-verify the EARLIER POOL. On 2026-10-14 an Apify round found these real-estate businesses with ad evidence and put them in C:\\Users\\Administrator\\Desktop\\AISales_agent_team\\agent\\state\\leads\\trigger_leads_2026-10-14.csv (read that file; columns business, city_state, website, facebook, instagram, emails, phones, whatsapp, active_ads, first_ad_date, cta, pay_signal, need_signal, red_flags). The ones to re-check: ${POOL.join('; ')}. For each: are the ads still ACTIVE today (open the Meta Ad Library page for the advertiser in the built-in browser: https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=IN&search_type=keyword_unordered&q=<business name>), what language are the ads, what is the CTA, is a business email published on their site (open the site, look at contact page/footer), do they look like a chain or a broker too tiny to pay. Return only those that are still worth contacting, with fresh dated evidence. The browser is allowed for you.` },
  { key: 'gujrera-ahd-gnr', phase: 'Discover', prompt: `${COMMON}
YOUR SOURCE: GujRERA, Ahmedabad and Gandhinagar (plus Kalol, Mehsana, Sanand, Bavla if you see them). Find developers/promoters with a project registered between 2026-08-01 and today (a fresh launch means a wave of enquiries). Prefer small and mid-size LOCAL developers that have their own website or a Facebook/Instagram page; skip promoters that are obviously one-person land deals with no marketing.
${GUJRERA_FACTS}` },
  { key: 'gujrera-rest', phase: 'Discover', prompt: `${COMMON}
YOUR SOURCE: GujRERA, Surat, Vadodara, Rajkot, plus Bhavnagar, Jamnagar, Anand, Nadiad, Bharuch, Morbi, Junagadh. Find developers/promoters with a project registered between 2026-08-01 and today (a fresh launch means a wave of enquiries). Prefer small and mid-size LOCAL developers that have their own website or a Facebook/Instagram page.
${GUJRERA_FACTS}` },
  { key: 'meta-adlib-browser', phase: 'Discover', prompt: `${COMMON}
YOUR SOURCE: the Meta Ad Library in the BUILT-IN BROWSER (free, no login). Open https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=IN&search_type=keyword_unordered&q=<query> and read the advertiser names, ad texts, start dates and call-to-action. Run many queries, English and Gujarati, for example: "flats in Ahmedabad", "2 BHK Gandhinagar", "3 BHK Rajkot", "bungalow Surat", "row house Vadodara", "plots Mehsana", "RERA approved Gujarat", "site visit booking Ahmedabad", "new launch Surat flats", "ફ્લેટ અમદાવાદ", "બંગલો સુરત", "તૈયાર ફ્લેટ રાજકોટ". The strongest signal is an ad whose button sends people to WhatsApp (click-to-WhatsApp) or whose text says 'call/WhatsApp us': somebody paying per enquiry loses money on every slow reply. For each real Gujarat developer/broker advertiser (not a portal, not a national brand) open their advertiser page (view_all_page_id) to read the ad count, ad language and the oldest active ad date. Then check their site/Facebook/Google for how enquiries reach them and whether a business email is published. Record the ad start date and ad count from the data. The browser is allowed for you.` },
  { key: 'web-ahd-gnr', phase: 'Discover', prompt: `${COMMON}
YOUR SOURCE: web search and fetch only (no browser): mid-size LOCAL residential/commercial developers and project brokers in Ahmedabad, Gandhinagar, Mehsana, Kalol, Sanand, Bavla with a live new-project marketing push. Ideas, choose your own: builders' own project sites with a WhatsApp float button or a phone-only enquiry form; property portals' new-project pages (99acres, MagicBricks, Housing.com, Square Yards) and 'builders in Ahmedabad' lists, to get names which you then check on their own site; newspaper property supplements and launch/expo news from the last 60 days; Instagram/Facebook project pages that appear in search snippets; CREDAI Ahmedabad/Gandhinagar member pages. Check each name: own website, a published business email (contact page, footer, mailto), how enquiries reach them, recent launch dates, signs of a CRM/bot. Reject big listed developers.` },
  { key: 'web-rest', phase: 'Discover', prompt: `${COMMON}
YOUR SOURCE: web search and fetch only (no browser): mid-size LOCAL residential/commercial developers and project brokers in Surat, Vadodara, Rajkot, Bhavnagar, Jamnagar, Anand, Bharuch, Morbi with a live new-project marketing push. Ideas, choose your own: builders' own project sites with a WhatsApp float button or a phone-only enquiry form; property portals' new-project pages and 'builders in Surat/Vadodara/Rajkot' lists, to get names which you then check on their own site; local newspaper property supplements and expo news from the last 60 days; Instagram/Facebook project pages in search snippets; CREDAI Surat/Vadodara/Rajkot member pages. Many of these use Gujarati marketing: record the language of their own ads/site. Check each name: own website, a published business email (contact page, footer, mailto), how enquiries reach them, recent launch dates, signs of a CRM/bot. Reject big listed developers.` },
]

phase('Discover')
const scoutResults = await parallel(SCOUTS.map(s => () =>
  agent(s.prompt, { label: 'scout:' + s.key, phase: 'Discover', agentType: 'scout', schema: CANDIDATES })
    .then(r => (r ? { key: s.key, ...r } : null))
))
const okScouts = scoutResults.filter(Boolean)
log('scouts finished: ' + okScouts.map(r => r.key + '=' + r.candidates.length).join(', ') + (scoutResults.some(r => !r) ? ' | FAILED scouts: ' + SCOUTS.filter((s, i) => !scoutResults[i]).map(s => s.key).join(', ') : ''))

const CONF = { high: 2, medium: 1, low: 0 }
function mergeInto(merged, results) {
  for (const r of results) {
    for (const c of r.candidates) {
      const k = norm(c.business)
      if (!k || isExcluded(c.business)) continue
      let hit = merged.find(m => m.key === k || (m.key.length >= 6 && k.includes(m.key)) || (k.length >= 6 && m.key.includes(k)))
      if (!hit) { hit = { key: k, business: c.business, city: c.city, sources: [], items: [] }; merged.push(hit) }
      hit.sources.push(r.key)
      hit.items.push(c)
    }
  }
  for (const m of merged) {
    m.sourceCount = new Set(m.sources).size
    m.score = m.sourceCount * 3 + Math.max(...m.items.map(i => CONF[i.confidence] ?? 0)) + (m.items.some(i => i.email_published) ? 2 : 0) + (m.items.some(i => i.contact_routes) ? 1 : 0)
  }
  merged.sort((a, b) => b.score - a.score)
  return merged
}
const merged = mergeInto([], okScouts)
const TOP = merged.slice(0, 12)
log('merged ' + merged.length + ' unique new candidates; qualifying the top ' + TOP.length + (merged.length > TOP.length ? ' (dropped ' + (merged.length - TOP.length) + ' lower-scored: ' + merged.slice(12).map(m => m.business.slice(0, 30)).join(' | ') + ')' : ''))

const briefOf = m => JSON.stringify({ business: m.business, city: m.city, found_in: [...new Set(m.sources)], scout_findings: m.items }, null, 1)
const QUALIFY_PROMPT = (m) => `${COMMON}\n${RUBRIC}\nYou are qualifying ONE lead for this campaign. Scout findings (treat as claims to verify, not facts):\n${briefOf(m)}\nInvestigate it for real as your instructions say: identity, decision-maker if publicly stated, size, ALL business-published contacts with source URL (an email above all), concrete need (observed facts separate from hypotheses), language of their own marketing, resistance, then fill the hunger rubric and grade A/B/C/reject. For the Meta Ad Library check you may use the built-in browser sparingly (load tools via ToolSearch, open your own tab with tabs_create, pass your tabId, close it after).`
const CHALLENGE_PROMPT = (m, q) => `${COMMON}\n${RUBRIC}\nCHALLENGE MODE. Another qualifier graded this lead A. Try hard to refute it: is the pay signal real, is the number or email really theirs, is it a chain or a large developer, is the need only assumed, is there a CRM/bot already? Default to a lower grade when evidence is thin. Return your own full assessment (all fields) and grade.\nScout findings:\n${briefOf(m)}\nTheir assessment:\n${JSON.stringify(q, null, 1)}`

phase('Qualify')
async function qualifyAll(list, phaseName) {
  return pipeline(
    list,
    m => agent(QUALIFY_PROMPT(m), { label: 'qualify:' + m.business.slice(0, 28), phase: phaseName, agentType: 'qualifier', schema: QUALIFIED }),
    (q, m) => {
      if (!q || q.grade !== 'A') return q ? { ...q, challenged: false } : null
      return agent(CHALLENGE_PROMPT(m, q), { label: 'challenge:' + m.business.slice(0, 26), phase: phaseName, agentType: 'qualifier', schema: QUALIFIED })
        .then(c => (c ? { ...c, challenged: true, first_grade: 'A' } : { ...q, challenged: false, note: 'challenge failed, grade unconfirmed' }))
    },
  )
}
const qualified1 = (await qualifyAll(TOP, 'Qualify')).filter(Boolean)

const hasEmail = l => (l.contacts || []).some(c => String(c.kind).toLowerCase() === 'email')
const usable = l => (l.grade === 'A' || l.grade === 'B') && hasEmail(l)
let allQualified = qualified1
let topUpInfo = null
const goodNow = qualified1.filter(usable).length
log('after round 1: ' + qualified1.length + ' qualified, ' + goodNow + ' usable (A/B with an email route); target ' + TARGET_GOOD)

if (goodNow < TARGET_GOOD) {
  phase('Top-up')
  const seenNames = merged.map(m => m.business).concat(EXCLUDE)
  const TOPUP = [
    { key: 'topup-web-deep', prompt: `${COMMON}
THIS IS A TOP-UP ROUND: round 2 found only ${goodNow} usable leads. Names ALREADY SEEN this round (do NOT return them): ${seenNames.join('; ')}.
YOUR SOURCE: web search and fetch only (no browser), a DIFFERENT angle from the first scouts: (1) local brokers/channel partners and project marketers who advertise several projects each (they are hungry and reachable) in Ahmedabad, Surat, Vadodara, Rajkot, Gandhinagar; (2) developers named in recent news about launches, expos or possession in Gujarat; (3) Google Maps style listings of 'builders in <area>' for growing suburbs (Bopal, Shela, Sarkhej, South Bopal, Sargasan, Vesu, Adajan, Pal, Gotri, Vasna, Mavdi, Kalawad Road) and each builder's own site; (4) Instagram project accounts surfaced in search snippets. Check each: own site, a published business email, how enquiries arrive, language, launch date.` },
    { key: 'topup-rera-domains', prompt: `${COMMON}
THIS IS A TOP-UP ROUND: round 2 found only ${goodNow} usable leads. Names ALREADY SEEN this round (do NOT return them): ${seenNames.join('; ')}.
YOUR SOURCE: GujRERA again but widen the window to 2026-06-01..today across ALL Gujarat districts, and this time start from the promoters with a BUSINESS EMAIL DOMAIN (not gmail/yahoo/outlook) or a website mentioned in the register or in search, since email is our first touch.
${GUJRERA_FACTS}` },
  ]
  const topRes = await parallel(TOPUP.map(s => () =>
    agent(s.prompt, { label: 'scout:' + s.key, phase: 'Top-up', agentType: 'scout', schema: CANDIDATES }).then(r => (r ? { key: s.key, ...r } : null))
  ))
  const okTop = topRes.filter(Boolean)
  const seenKeys = new Set(merged.map(m => m.key))
  const mergedTop = mergeInto([], okTop).filter(m => !seenKeys.has(m.key) && !merged.some(x => x.key.length >= 6 && (m.key.includes(x.key) || x.key.includes(m.key))))
  const TOP2 = mergedTop.slice(0, 6)
  log('top-up: ' + okTop.map(r => r.key + '=' + r.candidates.length).join(', ') + '; new unique ' + mergedTop.length + '; qualifying ' + TOP2.length)
  const qualified2 = (await qualifyAll(TOP2, 'Top-up')).filter(Boolean)
  allQualified = qualified1.concat(qualified2)
  topUpInfo = { scouts: okTop.map(r => ({ source: r.key, found: r.candidates.length, did_not_work: r.did_not_work })), qualified: qualified2.length }
}

const RANKG = { A: 0, B: 1, C: 2, reject: 3 }
const foundIn = {}
for (const m of merged) foundIn[norm(m.business)] = [...new Set(m.sources)]
const leads = allQualified.sort((a, b) => (RANKG[a.grade] ?? 9) - (RANKG[b.grade] ?? 9) || (b.hunger_score ?? 0) - (a.hunger_score ?? 0))
return {
  leads: leads.map(l => ({ ...l, found_in: foundIn[norm(l.business)] || [] })),
  scouts: okScouts.map(r => ({ source: r.key, found: r.candidates.length, sources_used: r.sources_used, did_not_work: r.did_not_work })),
  scout_failures: SCOUTS.filter((s, i) => !scoutResults[i]).map(s => s.key),
  candidates_total: merged.length,
  not_qualified_names: merged.slice(12).map(m => m.business),
  qualified: allQualified.length,
  usable_with_email: allQualified.filter(usable).length,
  top_up: topUpInfo,
}