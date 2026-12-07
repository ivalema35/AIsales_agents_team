# Synthesis: "How to Get Clients in 2026" (Nafay 3D, YouTube k6KvIidRsFY) for IV Infotech

Evidence base: four transcript extractions plus our research report (23 Oct) and the Campaign 1 diagnosis (20 Oct). The transcript is a machine Hindi dub of English speech. Garbled points are marked "GARBLED" or "UNCLEAR". I do not guess at them.

---

## 1. The video in one paragraph

A freelancer teaches a beginner how to land the first paying clients for websites, chatbots, WhatsApp bots and voice agents. The clients are small local businesses, plus some small US firms. His flow has four steps: find leads, work out the one need each lead has, send a short message, then close. He tells you to look professional first (site, own domain email, demos). He then shows four ways to find leads, and how to automate lead lists with Apify and Zapier. After that come the short message, a personal video as his "secret", two follow-ups, and prices. The examples are mostly US restaurants (San Francisco, New York). **How reliable is it?** Medium to low. It is one creator's personal story, and the extraction shows no reply logs or revenue data. "First client in two weeks" and the "guarantee" are claims. His own numbers disagree with each other (see 2.4 and 2.9). He points to tool links in the description, and we do not know if they are paid links. The tactics are mostly sensible. The numbers are not proof.

---

## 2. The basic strategies, in his order

### 2.1 The frame (00:00)
- **What:** four steps: find leads, qualify (decide which service to offer), message, lock the client.
- **How:** learn each lead source by hand first. Automate it after that. Then you can debug it when it breaks.
- **Rules:** no followers, no ad money. All methods are free to start.
- **Claim:** first client in two weeks.
- **UNCLEAR:** he says "three methods" and later "four". The chapter list says four.

### 2.2 Checklist before finding clients (00:43 to 07:43)
All of this comes before the first message.
1. **Portfolio site.** Put your photo first, so the client sees a real person. Add your story, your projects, an obvious contact page and testimonials. He says Western clients care about your story.
   - **Do not copy:** he says that if you have no testimonials, you can add fake ones that sound real. This is deceptive.
2. **Own domain and email on it.** Free subdomains (.site, Vercel, Netlify) and Gmail look amateur. If you must use Gmail, use your real name. His example is a cold email he got from a freelancer on a random Gmail address. He ignores such mails.
3. **One demo per service, matched to the lead's niche.** Do not send a restaurant site to a clothing brand. Anyone can say "I build websites", so show work.
4. **Operations.**
   - A booking link (Zoom or Google Meet). The tool is not named.
   - A payment method. Names are GARBLED; probably Wise, Payoneer and Remitly.
   - A Google Sheet tracking every lead: replied, followed up, converted. It gives you your conversion rate (his example is 100 messages sent, then count replies).
   - A video tool (probably Loom, GARBLED).
5. **Channel by region.**
   - India and Pakistan: Instagram DM and WhatsApp. He says people there do not check email.
   - US and West: email.

### 2.3 Dynamic offers (07:43)
- **What:** do not send one generic list of services. Look at the lead, find one visible need, and offer only the fix for it.
- **How:** check the Google Maps listing, the website, the Instagram bio and the posts. State what you saw first. Then make the one offer. Never add "I can also do voice agents, chatbots..."
- **Signal to offer map:**

| What he sees | What he offers |
|---|---|
| No website on Google Maps | "I saw you on Google Maps. You have no website. I'd like to build you one." |
| Old or ugly site | New design for better conversion and SEO |
| Slow site, bad on mobile | Mobile fix and SEO |
| Linktree in the Instagram bio | A real site on their own domain |
| Many unanswered customer questions on a post | A WhatsApp bot or voice agent |

- **Claim:** a small change in the pitch makes an order much more likely. No number.

### 2.4 The four finding methods (09:51)

**Method 1: Google Maps with the "Ask Maps" AI feature (10:24)**
- **How:**
  - Pick a service, a niche and a city.
  - Type: "find me restaurants in San Francisco that don't have a website but have a phone number".
  - Ask "find 20 more".
  - Copy names and phones into a Google Sheet.
  - Message each by hand (WhatsApp, iMessage or email).
- **Other niches named:** barbers and laundries. Ask Claude which business types need a website.
- **Claim:** "close to unlimited" leads.
- **Contradiction:** in the demo, each "find more" returned only 3 or 4 places.
- **Numbers (by hand):** about 100 emails give 5 to 10 replies, then 1 to 2 clients. He calls 1 to 2% good. A client pays about $1,000 or more.
- **UNCLEAR:** which rate each figure means. "Ask Maps" is a new feature we have not checked.

**Method 2: Meta (Facebook) Ad Library (14:36)**
- **What:** businesses already paying for ads. He calls it harder, but the leads already spend on marketing.
- **How:**
  - Open the Ad Library and choose "All ads".
  - Search a phrase like "DM to order" or "contact for price".
  - Look at where each ad's link goes.
  - If it goes to instagram.com or facebook.com, the business probably has no site. Open it and check.
  - Skip those with a good site.
  - For advertisers who have a site, pitch a fix for the ad-to-sale gap. His examples are a voice-agent follow-up, or an automatic message when someone clicks through.
- **Result in his live demo:** of about 5 checked, 2 or 3 were good targets. He gives no volume or reply numbers.

**Method 3: Instagram bios (19:02)**
- **What:** search bios for a signal, such as a Linktree instead of a site.
- **How:** it cannot be done by hand. He uses Apify and Zapier, covered later.
- **Claim:** none. He says "definitely try it". Search settings are not given.

**Method 4: LinkedIn Sales Navigator, then Apollo.io (19:41 to 27:47)**
- **How:**
  - Start the Sales Navigator Core free trial. It needs a card and about $90 to $100 a month afterwards. Cancel before the trial ends.
  - Use Lead and Account filters. His voice-agent example: HQ in the US, title Founder or Co-founder, industry dentists or healthcare, headcount 1-10 and 11-50.
  - Ask Claude or ChatGPT to choose the filters. For clinics it suggested job titles like practice manager and office manager.
  - LinkedIn caps direct messages at about 50 a month. Take the list to Apollo.io to get emails and phones, then write outside LinkedIn.
- **Rule:** headcount 1 to 50 is the sweet spot. Zero employees means no budget. Large firms rarely buy from freelancers.
- **Claim:** these clients pay well. The figure is GARBLED ("$000 $2000"; probably $1,000 to $2,000, a guess).
- **Skip, he says it himself:** he does not recommend using new accounts to get repeat trials.

### 2.5 Qualifying and finding needs (spread through the video)
- There is no separate qualifying chapter. For him, qualifying means "which one service fits this lead", and the table in 2.3 is the method.
- His only budget check is headcount 1 to 50. He skips leads that already have a good site.
- He does not cover checking who decides, budget size or timing. This is the thinnest part of his method.

### 2.6 Lead-finding automation with Zapier and Apify (27:47)
- **Stack and costs (his loose estimates):**
  - Apify: $5 free credit, then pay as you go.
  - Zapier: about a month free, then about $20 a month.
  - A Google Sheet with a header row.
- **Steps:**
  - In the Apify Store, pick the Google Maps scraper with the most reviews. His pick had about 1,800 reviews and 4.7 stars.
  - Set search "restaurant", location "New York", 10 places, filter "places without a website". Run it once.
  - In Zapier, describe the job to Copilot in plain words (the prompt is in the extraction).
  - Use the Apify trigger "actor run succeeded", then the Sheets action "Create Multiple Rows". Map name, phone and address.
  - A mapping error put the address in the email column. He fixed it by hand.
- **Daily schedule:** an example of 50 leads at 9 AM.
- **Cost claim:** about $4 per 1,000 places. If 5 of 1,000 order, that is about $5,000. That is 0.5% conversion, which is below his own 1 to 2%. It is an illustration, not a result.
- **Reuse:** the same pattern works with an Instagram hashtag scraper and an Ad Library scraper. For the Ad Library, check whether the ad's link URL is Instagram or Facebook.
- **Extra:** an AI agent step with "browse the web" opens each lead's site and judges it. The end of this part is cut off, so we do not know what he does with the result.
- **Auto outreach:** he says Zapier can send email or WhatsApp Business messages from the same Zap. He does not build it.
- **GARBLED:** the sentence on whether WhatsApp sending is "free". Do not rely on it.

### 2.7 The message to send (41:50)
- **Rule 1:** do not write it yourself. Describe the lead to Claude or ChatGPT and let it write it. He says many senders in India and Pakistan write bad emails, such as the whole mail in the subject line.
- **Rule 2:** 3 to 4 sentences. One observation, one link (your demo), one call to action. Nobody reads long emails.
- **Rule 3:** the call to action is a booking link or your phone number.
  - Make the link in Google Calendar: Booking pages, plus, availability, title "Consultation", 30 minutes.
- **Reconstructed pitch** (his words are GARBLED in the transcript): "Hi [Name], I came across [Business] on Google Maps and noticed you don't have a website. I built a quick demo like this [link]. You only pay if you like the result. Book a quick call: [link]."
- **Same text works on WhatsApp and Instagram DMs.**
- **Free first (Western clients only):** the client pays only after seeing the result. Even if they do not love it, he says, Western clients often pay for the effort. **Never do this in India or Pakistan.** He says people there take the site and disappear.

### 2.8 The "secret method" (46:40)
- A personal 1 to 2 minute video for each lead.
- Share your screen. Show their website, or their Google Maps listing if they have no site. Say what you would change. Keep your face camera on at the bottom.
- Record with Loom or OBS.
- **Best version:** build a quick demo site for them with Claude and show it. "I made this for you. I can tweak it. Let's talk price."
- **Claim:** it proves a real person is behind the message. Conversion goes "up a lot", he says. He replied to every such video he received (2 or 3).
- **Limit:** about 10, 15 or 20 leads a day, because each is slow.
- **UNCLEAR:** the earlier teaser said it lifts conversion "from 2-5% to 5-10%". Which rate that is, reply or client, is not stated. No proof.

### 2.9 When to follow up (48:54)
- Two follow-ups only: day 3 and day 7. Then stop.
- Ask Claude for a follow-up that slightly changes the pitch and makes it more attractive. It gave him three options.
- Expect a lot of silence and rejection.
- **UNCLEAR:** whether day 7 counts from the first mail or from the first follow-up.

### 2.10 How much to charge (50:02)
He says these are rough guides. Adjust for the client's size.

| Job | Local (currency not stated: INR or PKR) | International |
|---|---|---|
| One-page or landing site | about 15,000 up to ? (GARBLED, probably 40,000) | $300 to $600 |
| Multi-page site with backend, CRM, Zapier | from ? (GARBLED, probably 50,000) to 1,20,000, maybe 1.5 lakh for a big client | $800 to $2,000 |
| WhatsApp agent or voice add-on | 40,000 to 1 lakh | $600 up to ? (GARBLED, maybe about $1,000) |

- **Payment:** as a rule take a 50% deposit. As a beginner, show the result first and take payment before you hand over the real site and domain. Ask for the deposit once you have a few clients.
- He says you may get burned once or twice, and that is fine.

### 2.11 Homework (end of video)
- Today, pick 20 businesses on Google Maps. Not more than 20.
- Do it every day. Work by hand first, then add automation step by step.
- Third-world creators can pick US cities to sell to.

---

## 3. What he does differently from us

| His practice | Our practice | Who is probably right | Why |
|---|---|---|---|
| Real person first: photo, story, name, own domain email | Everything signed "IV Infotech". No name, no +91 number. 7 of 9 first emails went to shared inboxes | **He is right** | Matches our research: owners reply most, and the one reply we got came from a named personal WhatsApp message. Diagnosis rank 1. |
| Proof before outreach: portfolio, projects, testimonials. (Fake ones are wrong.) | The campaign page dropped the generic portfolio. No case study | **He is right** | Matches the research on being checkable before contact. Diagnosis: "relevant proof is missing". |
| One observed need per lead, then one offer | One offer for everyone. The "hunger" score picks leads. Need was inferred for all 22 | **He is right** | Matches the diagnosis: need was not observed for a single lead. But his signals (no website, Linktree) fit web design, not our product. |
| Very short message: 3 to 4 sentences, one observation, one link, one ask | 173 to 194 words, three asks, ROI claims, tracking on | **He is right** | Matches Gong, Smartlead and our diagnosis. The research suggests about 50 to 100 words; sources disagree on the lower limit. |
| Two follow-ups (day 3, day 7), each slightly changed | Touch 2 repeats the pitch (now held) | **Roughly agree** | Research says 3 to 5 touches over 2 to 3 weeks with new angles. His three touches are the low end. The new angle is what matters. |
| Volume: 20 leads a day, tracked in a sheet | 13 contacted in total, judged on replies and opens | **He is right on volume** | Research: 13 sends cannot teach us anything. Zero replies is 55% to 95% likely at published rates. |
| Personal video with his face on screen, about 1 to 2 minutes | A 38 to 40 second voice-over video and a per-lead page. About 0.9M tokens per contacted lead, 0 conversations | **Unknown** | Both are heavy cold assets. No controlled test exists. The difference is a visible person, and the diagnosis says ours was faceless. A small test is cheap. |
| Free-first, but only for Western clients | Free personalised demo to Indian developers | **He is right to warn** | Research: free work with no commitment attracts tire-kickers. Ask for a commitment instead (14 days of enquiry timestamps, or a pilot). Our product is not a website that can be copied, so "take and run" is less of a risk. |
| WhatsApp and Instagram DMs for India; auto-send from Zapier is possible | 7 cold WhatsApp marketing templates, 2 of 7 on time | **Half right** | Owners do live on WhatsApp. But Meta wants opt-in, and our templates hit the per-user cap (error 131049). Hand-typed one-to-one from the owner is the best-supported route, but still a grey zone. |
| Cold email from any domain mailbox, in bulk with automation | Cold email through Resend | **We must fix this** | Resend's policy (updated 13 Oct 2026) bans cold outreach and allows shutdown without warning. Use the owner's own mailbox, plain text, no tracking, small volume. |
| Only cold outreach. No referrals, partners or community | Mostly cold, and the research says this is the wrong mix | **Research is right, not him** | Referrals and partners are the top source in every agency survey we found. Cold is the top source for about 6% of agencies. He sells $300 to $2,000 sites to many small shops. We sell to few developers. |
| Claims 5 to 10 replies and 1 to 2 clients per 100 emails | Published cold-email replies: 0.45% to 4.5% per email. Belkins: about 0.016% meetings per email | **We should not trust his numbers** | His reply rate is at or above the best published one. The client rate is far above any meeting rate we found. His own $5,000 example implies 0.5%. His offer is cheap and local, so rates may differ, but plan on the research. |
| Prices: one-off. WhatsApp agent 40,000 to 1 lakh (INR or PKR unclear). 50% deposit | Rs 40K setup plus Rs 25K a month | **Nobody proven. The monthly fee is our weak point** | His WhatsApp range does bracket our Rs 40K setup. He mentions no monthly fee. The research says Rs 25K a month sits near agency retainers but far above self-serve plans. Test prices in conversations. |
| Needs checked from public signals (Ad Library, Maps, bios) | Need unseen. Only 3 of 9 contacted clearly run click-to-WhatsApp ads | **He is right in method** | Ad Library is the one method that maps to our buyer: it shows who pays for ads. See section 5. |

---

## 4. What to copy, what to skip, what to test first

### Copy
1. **A named human on every message:** owner's photo, name, +91 number. Do the profile basics (Google Business Profile, LinkedIn photo) in 1 to 2 days. This matches our research.
2. **A short message with one observation, one offer and one ask.** Open with what you saw about them. Make the ask answerable in a word ("Want me to send a free 1-minute sample chat?"). His "booking link or phone number" is the fallback. For a first touch, our diagnosis prefers a one-word reply.
3. **One visible need per lead, written from evidence.** Mark each fact "observed" or "inferred".
4. **Meta Ad Library as the lead source.** It shows who pays for ads right now. We still need to check whether the library shows the WhatsApp button on India ads. The video only checks the link destination.
5. **Small daily batch plus a tracking sheet.** Count by stage: sent, replied, commitment, call, proposal, win.
6. **Follow up at day 3 and day 7 with a new angle each time.** Stop after that.
7. **Learn by hand first, then automate.** This fits our own rule R10 (do not add more research or building while leads sit uncontacted).

### Skip, and why
- **Fake testimonials.** Deceptive. It would destroy trust.
- **Bulk WhatsApp or email auto-send from Zapier.** Breaks Meta opt-in rules and Resend's rules. Our own cold WhatsApp test had 2 of 7 on time.
- **Mass scraping to send to 1,000 businesses.** His "$4 per 1,000" argument only works with mass sending. That conflicts with the research on small, hand-picked lists. It also has platform-rule and privacy risk (DPDP duties start 13 May 2027).
- **Free-first for Indian clients.** He himself says not to.
- **The LinkedIn paid trial plus Apollo, for now.** It costs about $90 to $100 a month, is US-centric, and we do not know if Gujarat developers use LinkedIn. Skip the repeat-trial trick. Skip LinkedIn automation tools (ban risk).
- **Signals that do not match our product:** no website, Linktree, old site. Developers have websites.
- **His reply and client rates, and his prices.** Unproven or GARBLED. Use section 8 of our research report.
- **A fast job to sell: the "build their site with Claude" video.** Different product from ours.

### Test first (3 items)

**Test 1: Find 20 qualified developers through the Ad Library, by hand.**
- **First step:** in one sitting (about 2 to 3 hours), search the Ad Library for Gujarat real-estate ads (Ahmedabad, Surat, Vadodara, Rajkot, Gandhinagar). Check which ads send people to WhatsApp. Write down for each lead: the ad, how many ads they run, the owner's name, how to reach them. Mark each fact observed or inferred.
- **Stop rule:** if you cannot find 20 with a WhatsApp-bound ad and a named owner, the signal is too rare for this segment. Loosen the filter once. If it still fails, test another segment (education or solar, per the diagnosis).

**Test 2: Named, short, three-touch message to those 20, then 20 more.**
- **First step:** the owner writes (with Claude's help) one message of 50 to 100 words with one observation and one question. Send from the owner's own mailbox, plain text, no tracking, with name and +91. Touches on day 0, 3 and 7, each with a new angle. Add a hand-typed WhatsApp or a call to the same person. Send WhatsApp one at a time, few a day, and stop at the first no.
- **Stop rule (from the research):** 0 conversations from 40 contacts means do not scale. Keep email only for warm follow-ups. 2 or more conversations per 40 means keep. Do not judge by opens or reply rate alone.

**Test 3: The owner's face video, as touch 2 for 10 of the 20.**
- **First step:** record a 60 to 90 second video for each of 10 leads. The owner's face is on screen, and he shows the lead's own ad and what happens when someone taps it. Send as touch 2. Send plain text touch 2 to the other 10.
- **Stop rule:** drop it if it takes more than about 15 minutes per video, or if 10 videos give 0 conversations. At this size we cannot prove the video works. We can only learn whether it is worth the owner's time.

---

## 5. How an agentic system could do the automatable parts

His automation stops at "leads in a sheet". He shows no reply handling, no sending limits and no stop rules. Ours must add those. The brain (the decision-maker agent) should hold the daily budget (10 to 30 sends), choose the order (follow-ups first, then new touches), and apply the stop rules from the research report.

| Stage | What agents can do | Safe limits and rules | What the human does |
|---|---|---|---|
| **Lead finding** | A finder agent searches the Ad Library by city and keyword, and Google Maps for owner contacts. It uses Apify actors where scraping is needed. An Apify connector already exists in this environment. | Hand-picked lists only. Check the actor's terms. No bought lists. Note: I believe the official Ad Library API does not cover ordinary commercial ads in India, so this likely needs a scraper or manual browsing. Check this. | Approves each batch of 20 before any contact. |
| **Qualifying** | A qualifier agent builds a dossier: location, ads running, where ads send people, owner name, size, evidence links. It scores against a hard ICP gate. | Marks each fact observed or inferred. Rejects leads with no observed need or no reachable named owner. | Decides borderline leads. Confirms who really decides. |
| **Finding the need** | Same agent checks the visible gap: ad to WhatsApp, enquiry form, site chat button, sign of a stock greeting. | Do not claim "slow replies" without evidence. Real reply time comes only from the lead's own timestamps. | Asks for the 14 days of timestamps in the first conversation. |
| **Personal assets** | A writer agent drafts the 50 to 100 word message and a 3-line video brief with screenshots of their ad. A reviewer agent checks banned words, unsupported claims and length. | No ROI multipliers. Say only what we have built. | The owner approves the text and records the face video himself. |
| **Sending** | A sender agent sends from the owner's mailbox on a schedule: plain text, no pixel, working hours, no Sundays or festivals. For WhatsApp, it prepares a ready message and a tap-to-send link for the owner. | Cap of 10 to 30 a day in total. No cold WhatsApp templates. No cold mail through Resend. Pause on bounces or complaints (my suggestion: pause after 2 bounces in a batch). Stop on any reply, "no" or unsubscribe. Keep a suppression list. | The owner taps send on WhatsApp. Few a day. This stays a grey zone under WhatsApp's consumer terms. |
| **Follow-up** | A follow-up agent schedules day 3 and day 7 and writes a new angle each time. A reply-watcher classifies replies (positive, commitment, no, auto-reply) and alerts the owner within minutes. | Never repeat the same pitch. Stop after touch 3. Alert by push, not only by WhatsApp template. | The owner answers all real replies, in his own words, quickly. |
| **Tracking** | A dashboard shows counts by stage and source, hours spent, and the weekly stop-rule check. | Count only qualified signals (scanners and team opens made 6 of 8 early signals false). Count commitments, not opens. | Reviews weekly. Confirms the scale, change or stop decision. |

**Needs the human, not automatable:**
- The face, voice and phone calls, and every real conversation after the first reply.
- Referrals, partners, CREDAI and other warm routes. The research ranks these first.
- The offer, price and pilot terms, and any promise about delivery.
- Approving lists and templates, and a one-hour lawyer check before going past about 100 contacts.
- Closing the deal and running the pilot.

---

## What is unclear in the transcript (do not rely on these)
- Whether the method count is three or four.
- The payment tool names and the video tool name (guessed from sound).
- What the "5-10%" and "1-2%" figures mean exactly.
- All price figures marked GARBLED, and the currency.
- The LinkedIn client value ("$000 $2000").
- Whether the WhatsApp Business send in Zapier is free or limited.
- What the Zapier AI agent does after judging a site (the sentence is cut off).
- Whether the day-7 follow-up counts from the first mail or the first follow-up.
- All tool prices (spoken loosely, may be out of date).

Our files used: `C:\Users\Administrator\Desktop\AISales_agent_team\agent\docs\SALES_STRATEGY_RESEARCH_2026-10-23.md` and `C:\Users\Administrator\Desktop\AISales_agent_team\agent\docs\CAMPAIGN1_DIAGNOSIS_2026-10-20.md`.