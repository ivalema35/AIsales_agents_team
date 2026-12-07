export const meta = {
  name: 'master-video-script',
  description: 'Three independent English script drafts for the 40-50 s master explainer video, judged by four developer personas (non-tech, busy, Gujarat real estate); returns drafts and scores',
  phases: [
    { title: 'Draft', detail: '3 drafters, 3 different angles' },
    { title: 'Judge', detail: '4 developer personas score every draft' },
  ],
}

const SCRIPT = {
  type: 'object',
  properties: {
    title: { type: 'string' },
    angle: { type: 'string' },
    scenes: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          seconds: { type: 'string', description: 'for example 0-4' },
          visual: { type: 'string', description: 'what is on screen: characters, WhatsApp chat animation, board; mention which words are personalised with {PROJECT} {CITY} {TIME}' },
          caption: { type: 'string', description: 'large on-screen caption, max 9 words' },
          voice: { type: 'string', description: 'the spoken line, simple English' },
        },
        required: ['seconds', 'visual', 'caption', 'voice'],
      },
    },
    voice_word_count: { type: 'number' },
    cta: { type: 'string' },
    why_it_works: { type: 'string' },
  },
  required: ['title', 'angle', 'scenes', 'voice_word_count', 'cta', 'why_it_works'],
}

const FACTS = `You write the script for ONE master explainer video (vertical 9:16, 40-50 seconds, about 95-115 spoken words) that Ivinfotech (a software company in Mehsana, Gujarat) sends on WhatsApp to a real estate developer in Gujarat. It will be personalised per developer only by on-screen variables {PROJECT} (their project name), {CITY} and {TIME} (an example night time such as 10:47 PM); everything else is identical for all of them.
WHAT WE SELL (the only things you may promise): an automatic WhatsApp reply on the developer's own enquiry number that answers EVERY new enquiry within about a minute, day and night, with the project brochure, three quick questions (budget, BHK, preferred visit time) and a site-visit slot to pick; one simple board where the whole sales team sees every enquiry and who is hot; automatic follow-up reminders on day 1, 3 and 7 so no enquiry is forgotten; a human from the team takes over whenever the buyer wants. The sales team stays; they only talk to ready buyers.
THE AUDIENCE: busy developer-owners in Gujarat, NOT technical, they watch on a phone, WhatsApp plays the video MUTED first, so the large captions must carry the whole meaning; sound plays only if they tap. They care about ROI (every ad rupee buys an enquiry; a late first reply wastes it), time saved for their team, and growth (more site visits). They ignore anything that sounds like tech or hype.
HARD RULES: no prices; no invented statistics or percentages; never say or imply that THEIR replies are slow (describe a generic buyer story instead); RERA safety: never say a project is registered or that a flat is booked, say "site visit" or "enquiry" only; no words like AI, bot, CRM, automation, software, platform: say "automatic WhatsApp reply" and "one enquiry board"; plain words a school student understands; calm respectful tone (some leads are ultra-premium, so no shouting, no emojis); the first 8 seconds must already deliver the whole point so a viewer who stops there still gets it; end with ONE easy action: tap "Yes, send the demo" (a WhatsApp button under the video) or reply YES. Past feedback on our older videos: "not engaging, does not explain": so show the idea as a WhatsApp chat story, do not lecture. Characters allowed: a buyer (a young couple or a young man), the developer/owner, a sales executive, and a friendly assistant icon; keep it simple 2D illustration with a phone and chat bubbles.`

const ANGLES = [
  { key: 'time-roi', brief: `ANGLE A - time and money. Open with the ad rupee: an ad is paid for to get enquiries, and the first reply decides whether it becomes a site visit. Show the saved hours of the sales team and the visits that are not lost. ROI and time saving are the heart.` },
  { key: 'night-story', brief: `ANGLE B - one buyer's night. A single story: a buyer taps the {PROJECT} ad at {TIME}, and two versions of the same night are shown side by side (waiting until morning versus getting a reply within a minute with the brochure and a visit slot). The comparison is the heart.` },
  { key: 'owner-calm', brief: `ANGLE C - calm owner's view. Speak to the owner as an equal: three small worries of every busy developer (enquiries piling up, follow-ups forgotten, team time wasted on tire-kickers) and three matching answers shown on one enquiry board. Premium, quiet, no hype.` },
]

phase('Draft')
const drafts = await parallel(ANGLES.map(a => () =>
  agent(`${FACTS}\n\n${a.brief}\nReturn 6 to 8 scenes that add up to 40-50 seconds. Count the words of the voice lines for real (voice_word_count). Every caption is at most 9 words.`,
    { label: 'draft:' + a.key, phase: 'Draft', schema: SCRIPT })
    .then(r => (r ? { key: a.key, ...r } : null))
))
const ok = drafts.filter(Boolean)
log('drafts: ' + ok.map(d => d.key + ' (' + d.voice_word_count + ' words)').join(', '))

const PERSONAS = [
  { key: 'luxury', text: `You are the owner of a small Ahmedabad developer selling ultra-premium 4 and 5 BHK flats from Rs 4.50 crore. You are brand-protective, proud, a little suspicious of anything automatic ("my buyers want a personal touch"), and you only reply to messages that respect you. You are not technical.` },
  { key: 'volume', text: `You are a partner of a Rajkot developer that just launched a 422-unit project and runs about 160 paid ads, all tapping into one WhatsApp number. You are busy, practical, you think in leads and site visits, you are not technical.` },
  { key: 'corporate', text: `You are a founder of a Gandhinagar developer with several projects, a corporate premium image and ads running for months. You like clean, professional communication, you read it on your phone between meetings, you are not technical.` },
  { key: 'newlaunch', text: `You are the managing director of an Ahmedabad developer with a brand-new project (show house just ready), a small sales team and a Facebook lead form. You are time-poor and curious about anything that saves your team time, you are not technical.` },
]
const JUDGE = {
  type: 'object',
  properties: {
    persona: { type: 'string' },
    scores: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          script_key: { type: 'string' },
          understood: { type: 'number', description: '1-10: did you understand what is offered without any tech knowledge, with the sound OFF' },
          would_reply: { type: 'number', description: '1-10: would you tap Yes / reply today' },
          trust: { type: 'number', description: '1-10: respectful, credible, not pushy' },
          ignore_reason: { type: 'string', description: 'the single most likely reason you would swipe away' },
          best_moment: { type: 'string' },
          fix: { type: 'string', description: 'the one concrete change that would raise your reply chance most' },
        },
        required: ['script_key', 'understood', 'would_reply', 'trust', 'ignore_reason', 'fix'],
      },
    },
    best_key: { type: 'string' },
    must_change: { type: 'array', items: { type: 'string' } },
  },
  required: ['persona', 'scores', 'best_key', 'must_change'],
}

phase('Judge')
const brief = JSON.stringify(ok.map(d => ({ key: d.key, title: d.title, angle: d.angle, scenes: d.scenes, cta: d.cta })), null, 1)
const judged = await parallel(PERSONAS.map(p => () =>
  agent(`${p.text}\nA software company from Mehsana sent you this on WhatsApp. You see three alternative scripts (A/B/C) of the same video and must judge each as if you were watching it on your phone, muted first. Be honest and a little harsh: most such messages get ignored. Judge only what is in the scripts; do not research anything.\n\nSCRIPTS:\n${brief}`,
    { label: 'judge:' + p.key, phase: 'Judge', schema: JUDGE })
))
return { drafts: ok, judges: judged.filter(Boolean) }