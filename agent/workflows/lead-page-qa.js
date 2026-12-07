export const meta = {
  name: 'lead-page-qa',
  description: 'Three-lens QA of the IV Infotech lead landing page (visual, claims/compliance, non-tech comprehension) before it goes live on ivinfotech.com/campaign',
  phases: [{ title: 'QA', detail: 'visual + claims + comprehension lenses in parallel' }],
}

const ROOT = 'C:/Users/Administrator/Desktop/AISales_agent_team'
const STILLS = ROOT + '/agent/state/outreach/assets/stills'
const SRC = ROOT + '/agent/pages/template/index.html'
const LEADS = ROOT + '/agent/pages/leads.json'
const VOICE = ROOT + '/agent/state/outreach/assets/master_voice_en_v2.txt'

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
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          where: { type: 'string' },
          problem: { type: 'string' },
          fix: { type: 'string' },
        },
        required: ['severity', 'where', 'problem', 'fix'],
      },
    },
  },
  required: ['verdict', 'summary', 'findings'],
}

const CONTEXT = `
CONTEXT: IV Infotech (software company, Mehsana, Gujarat) will send a WhatsApp marketing template with a video header to Gujarat real-estate developers who run WhatsApp ads. The template has a URL button "See details" that opens this landing page: https://www.ivinfotech.com/campaign/<slug>. The page sits inside the real ivinfotech.com site (site navbar on top, site footer at the bottom; both are the existing live site, not ours). One page template, four lead pages: Pride Aura (Rajkot, blue "volume" tone), BRIJ Sandalwood (Gandhinagar, cream/green "corporate"), NB Legacy Tower (Ahmedabad, dark navy+gold "luxury"), Elenza Gardens (Ahmedabad, teal "launch"). Page language is English; the audience are NON-TECH business owners who have no time. The page goal: make the visitor tap "Yes, send the demo" (opens WhatsApp chat with IV Infotech). The service being pitched: an automatic first reply on WhatsApp for every ad enquiry (brochure + 3 quick questions + site-visit slot), a simple board for the sales team, polite reminders on day 1/3/7, team can join any chat. Rule: no fake testimonials, no invented numbers presented as results, no fake buyer enquiries. The owner's name must not appear.
Screenshots (full-page chunks, each one screen high, in order 00,01,02,...) are in ${STILLS}: site_<key>_m_NN.png = phone 390px wide, site_<key>_d_NN.png = desktop 1280px wide; keys: pride, brij, nb, elenza. (There are also older chunk_pride_* files: ignore them.) The page source (template with {{PLACEHOLDERS}}) is ${SRC}; per-lead data is ${LEADS}; the video's voice script is ${VOICE}. Read images with the Read tool. Do NOT modify any file; you are a reviewer. Be concrete and brief: cite chunk file names / section names. Only report issues that are real; do not pad.`

phase('QA')
const lenses = [
  { key: 'visual', prompt: `You are a senior product designer doing visual QA. ${CONTEXT}
YOUR LENS: layout and visual quality. Look at ALL four tones on phone and desktop (view every chunk of pride mobile+desktop, and at least the hero, the middle and the end chunks of nb, brij and elenza on both). Look for: overlaps (sticky bottom bar, fixed site navbar covering content), clipped or wrapped text, low contrast (especially the dark NB tone and the final blue/teal CTA band), inconsistent spacing, tiny tap targets, odd empty gaps, anything that looks broken or unprofessional, the video poster/controls, the example chat mocks, the calculator on phone, FAQ. Also judge whether the page feels premium enough for the NB (luxury) tone and trustworthy for the others. Give a verdict and concrete CSS/layout fixes.` },
  { key: 'claims', prompt: `You are a compliance and honesty reviewer (India: WhatsApp Business messaging policy, DPDP Act consent basics, advertising honesty). ${CONTEXT}
YOUR LENS: every statement the page and the video voice script make. Read ${SRC}, ${LEADS} and ${VOICE} fully. List each factual or promissory claim (e.g. "reply in about a minute, even at night", "free demo, no obligation", "reminders on day 1, 3 and 7", "on your own number", "we never share your number", "Reply STOP", "your team can join any chat", the calculator and its disclaimer, "We set it up and look after it", FAQ answers like what happens when I tap the button / cost / which number it uses). For each, say: supportable as a promise for a demo/service, needs owner confirmation first, or should be softened/removed - and give replacement wording. Also check: does the page truthfully say who we are and why they are seeing it ("You are seeing this page because your project advertises on WhatsApp") without sounding creepy; opt-out clarity; does anything imply a relationship/partnership with the lead, Meta/WhatsApp, or a result guarantee; is the example data clearly labelled as example; any risk in using the lead's project name on the page. Give a verdict and exact wording fixes.` },
  { key: 'comprehension', prompt: `You are role-playing the reader: the owner/marketing head of a mid-size Gujarat real-estate developer, not technical, very busy, English is your second language, you get dozens of vendor pitches, you just received a WhatsApp video from an unknown software company and tapped "See details". ${CONTEXT}
YOUR LENS: comprehension and persuasion. Read the page text from ${SRC} (imagine placeholders filled with the project from ${LEADS}) and look at the hero + a few other chunks of one page on phone (site_pride_m_*). Answer honestly: within 5 seconds do I know what this is and what I get? Is any word jargon (board, slot, funnel, automation...)? Does the page connect to MY business problems and to time saved and ROI, in my language of money and site visits? Does the calculator make sense to me, do I trust its numbers, is it too much? What makes me hesitate (who are they, what does tapping cost me, will I get spammed, will they call me)? Is the page too long on a phone? What single thing would most raise the chance that I tap "Yes, send the demo"? Give a verdict plus specific copy and ordering changes (exact replacement text where you can).` },
]
const results = await parallel(lenses.map(l => () => agent(l.prompt, { label: 'qa:' + l.key, phase: 'QA', schema: FINDING })))
return lenses.map((l, i) => ({ lens: l.key, result: results[i] }))
