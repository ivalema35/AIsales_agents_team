export const meta = {
  name: 'lead-page-qa-r2',
  description: 'Wave-2 QA of the lead landing pages + first-touch email drafts + WhatsApp template parameters: visual (long names, tones), claims/wording per lead (incl. a reseller lead), and the recipient view. Read-only.',
  phases: [{ title: 'QA', detail: 'visual + claims + recipient lenses in parallel' }],
}

// args: { keys: ["greatspaces","swagat","parshwanath","spaceage"], stills: "<abs path of the stills folder>" }
const ROOT = 'C:/Users/Administrator/Desktop/AISales_agent_team'
const STILLS = args.stills || (ROOT + '/agent/state/outreach/assets/stills')
const KEYS = args.keys
const SRC = ROOT + '/agent/pages/template/index.html'
const LEADS = ROOT + '/agent/pages/leads.json'
const DRAFTS = ROOT + '/agent/state/drafts/' + (args.drafts || 'campaign1_v2')
const FACTS = ROOT + '/agent/state/campaigns/_wave2_factcheck.json'

const FINDING = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['ready', 'ready_after_small_fixes', 'not_ready'] },
    summary: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          lead: { type: 'string', description: 'lead key, or "all"' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          where: { type: 'string' },
          problem: { type: 'string' },
          fix: { type: 'string', description: 'exact replacement text or exact change, so it can be applied without guessing' },
        },
        required: ['lead', 'severity', 'where', 'problem', 'fix'],
      },
    },
  },
  required: ['verdict', 'summary', 'findings'],
}

const CONTEXT = `
CONTEXT: IV Infotech (software company, Mehsana, Gujarat) is preparing WAVE 2 of a campaign that sells an automatic first reply on WhatsApp to Gujarat real-estate developers/brokers who advertise. Each lead gets (a) a first-touch EMAIL with a banner, a "Watch the video" button to a private unlisted landing page https://www.ivinfotech.com/campaign/<slug>, and a "Try the demo on WhatsApp" button, AND (b) an approved WhatsApp marketing template "iv_en_realestate_demo_v1" sent the same day to the WhatsApp number the business publishes (body: "Namaste {{1}}, We are IV Infotech, Mehsana. We saw your ads for {{2}}. ..." with {{1}} = "<Brand> team" and {{2}} = project; header video; URL button "See details"; quick replies "Yes, send the demo" / "No, thanks"; footer "Reply STOP to opt out"). The page sits inside the real ivinfotech.com site (site navbar on top, site footer at the bottom: the live site, not ours). One page template (${SRC}) with per-lead data in ${LEADS} (leads with "wave": 2 are the ones under review: keys ${KEYS.join(', ')}). The page template was already QA'd in wave 1 (visual, claims, comprehension); wave 2 changed only: the per-lead wording fields hook / ads_phrase / ads_seen / extra_note, new leads, new tones mix, and longer project names. The independent fact-check of each lead's public facts is in ${FACTS} (what the ads really say, the unit types, what NOT to claim). The email drafts are in ${DRAFTS} (email_<key>.txt = body with markup, email_<key>.subject.txt, email_<key>.to.txt = recipient address). Screenshots (full-page chunks, one screen high, in order 00,01,...) are in ${STILLS}: site_<key>_m_NN.png = phone 390px, site_<key>_d_NN.png = desktop 1280px.
${args.pass_note ? 'PASS 2 NOTE (a first QA pass already happened and its findings were applied; verify the fixes and hunt for regressions or anything the first pass missed): ' + args.pass_note + ' ' : ''}
Hard rules of the owner: no personal names of our staff in any outgoing text (we sign "IV Infotech"); no fake buyer enquiries; claims stay soft and true ("can get an automatic reply in about a minute"); never say "your ads" in the EMAIL (we do not know who runs them) and never "free" or "instant" in email copy; no invented results; the lead's name appears only on its own unlisted noindex page; any mock chat is labelled Example; the pitch is WhatsApp automation, the video only explains it. Read images with the Read tool. Do NOT modify any file; you are a reviewer. Be concrete and brief; cite file names / section names. Only report issues that are real; do not pad.`

phase('QA')
const lenses = [
  { key: 'visual', prompt: `You are a senior product designer doing visual QA. ${CONTEXT}
YOUR LENS: layout and visual quality of the ${KEYS.length} wave-2 pages on phone AND desktop (view the hero, middle and end chunks of every key on both; more if something looks off). Focus on what is NEW: long project names ("Great Spaces Aaroham", "Parshwanath Emerald", "Swagat Cilantra", "Arvind Sensora") and long chips ("4 BHK Penthouse", "4B3HK villa", "400 sq yd plot") wrapping, clipping or breaking the hero, the sample chat, the sticky bottom bar or the final CTA; the extra footer sentence on the Space Age page; low contrast in each tone (luxury navy+gold, teal launch, green corporate, blue volume); overlap with the fixed site navbar; the video poster and play button; tiny tap targets. Give a verdict per page and concrete CSS/layout fixes.` },
  { key: 'claims', prompt: `You are a compliance and honesty reviewer (India: WhatsApp Business messaging policy, DPDP Act basics, advertising honesty, trademark/affiliation risk). ${CONTEXT}
YOUR LENS: every statement about the LEAD in the page (${LEADS} hook, ads_phrase, ads_seen, extra_note, city, project, chips; and how they land in the template at the "From IV Infotech..." line and the footer), in the email drafts, and in the template parameters. Check each against ${FACTS}: is it true as written, is anything implied that the fact-check says not to claim (price, "4 BHK" for Aaroham, "lead form" for Parshwanath, Bavla, RERA/launch statements, Adani/Arvind endorsement)? Check the Space Age page specially: the project belongs to a third-party developer (Arvind SmartSpaces) and Space Age is a reseller: is non-affiliation clear enough, is there any logo/brand imitation, does the email read as if we pitch Arvind? Check the email drafts for the owner's copy rules (no "your ads", no "free", no "instant", no personal names, soft wording, correct recipient domain for the lead). Also say whether a WhatsApp template saying "We saw your ads for {{2}}" with {{2}} = the given project name is true for each lead. Give a verdict and EXACT wording fixes.` },
  { key: 'recipient', prompt: `You are role-playing the recipient: for each lead the owner/marketing head (Great Spaces: premium villas Vadodara; Swagat: Surat apartments and penthouses; Parshwanath: an old Ahmedabad developer with an Adalaj 2 BHK project; Space Age: a small Ahmedabad channel-partner/reseller firm). You get an email and a WhatsApp from an unknown software company on the same day. ${CONTEXT}
YOUR LENS: persuasion and trust, per lead. Read the email draft of each key (and glance at the first page screen on phone). Within 5 seconds do I know what they sell and what they want from me? Does the email feel like spam or like a careful, specific note? Is the subject clear? Is receiving BOTH an email and a WhatsApp on the same day too pushy, and what ordering or wording makes it feel less so (for example the email saying that a WhatsApp message is coming)? Is anything in my page or email embarrassing about MY business (wrong project, wrong size, wrong claim)? What single change would most raise the chance that I tap Watch the video or Try the demo? Give a verdict per lead plus exact replacement text.` },
]
const results = await parallel(lenses.map(l => () => agent(l.prompt, { label: 'qa:' + l.key, phase: 'QA', schema: FINDING })))
return lenses.map((l, i) => ({ lens: l.key, result: results[i] }))
