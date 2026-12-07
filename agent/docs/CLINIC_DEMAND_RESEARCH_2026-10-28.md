# Clinic demand research - 28 Oct 2026

**Sawal:** Gujarat ke doctor-owned clinics (dental, skin / hair / cosmetic, physio) ko WhatsApp patient desk ki sach me zaroorat hai, aur kya wo uske paise denge?
**Kaise hua:** 9 agents (7 evidence lenses + synthesis + skeptic), kisi ko contact nahi kiya, koi fake enquiry nahi. Raw result: `agent/state/clinic_demand_research_result_2026-10-28.json`.

---

## 1. Verdict

**Abhi BUILD ka GO nahi. Sirf ek sasta test (Rs 0, ~3 hafte) ka GO.**

| Kisne | Label | Matlab |
|---|---|---|
| Synthesis agent | GO_WITH_CHANGES | "jaisa plan tha waisa evidence support nahi karta; narrowed version ko cheap test milna chahiye, build nahi" |
| Skeptic agent | INCONCLUSIVE | "GO likhna galat hoga: jo prove hua wo ads ka demand hai, desk ka nahi; NO_GO bhi nahi, kyunki decisive cheezein kabhi measure hi nahi hui" |
| **Mera call** | **INCONCLUSIVE** | Test chalao. Test khatam hone tak **freeze**: clinic demo-bot flow, per-clinic videos, naya API number, coaching par switch. |

**Ek line me kyun:** jo sabse pakka fact mila wo ek *payment* hai (83+ Gujarat clinics Meta ko paise dekar aisi ads chalate hain jinka button WhatsApp kholta hai), koi *pain* nahi. Ye nahi dikha ki doctor ek alag WhatsApp desk ke paise dega.

---

## 2. Kya prove hua / kya nahi

**Prove hua (sources ke saath, lower bounds):**
- 28 Oct ko kam se kam **83 Gujarat clinics** ke active Meta ads WhatsApp kholte hain (dental 22, skin/cosmetic/hair 50, physio 11). Shehar: Ahmedabad 44, Surat 18, Rajkot 15, Vadodara 6, Gandhinagar 2, **Mehsana 0 independent**. Unme se 5 clinics 6+ mahine se chala rahe hain (sabse purana Velveta, Gandhinagar, Aug 2025).
- Reminders no-show ko lagbhag ek chauthai kam karte hain (pooled trials, mostly hospital / public clinics).
- 36 public reviews, 12 clinics (56 me se): unanswered call / ignored message / broken booking. 14 reviews 2025-26 ke.
- Is desk jaisi cheez pehle se bikti hai: **ConnectAI Rs 1,999/month + Rs 1,000 onboarding**, Eka Care ne **26 Oct** se WhatsApp booking agent (Gujarati listed) ka ad chalu kiya, clinic software reminders ke saath Rs 499-2,100/month.

**Prove NAHI hua (sirf maana gaya):**
1. Slow reply se clinics ka booking jaata hai (koi healthcare study nahi; sirf US sales-lead studies aur vendor claims).
2. Koi doctor stand-alone desk ke paise dega (sab customer counts vendor claims; sirf ek hint: OPDly ke ~100 sign-ups me ~10 payer, wo bhi self-reported).
3. WhatsApp reminder receptionist ke call se behtar hai (Cochrane: call = text; ek Argentine preprint haan, ek Indian trial null).
4. Ad me jo number hai wo doctor ka apna hai (**12 sample me 0 verified**; 5 desk / hospital / branch lines, 4 chains, 3 agency-run).
5. 6-month recall ya review request bikega (adult recall ka clinical backing nahi; clinics already reviews maangte hain, patients ko bura lagta hai).

**Contradictions jo khuli hain:** (a) clinics enquiries ke liye ads par paise lagate hain par reviews me lost enquiries almost nahi dikhte (1,357 newest reviews me sirf 5 = 0.4%) - lekin jise phone hi nahi laga wo review kabhi likhta hi nahi, isliye reviews na confirm karte na refute; (b) 6 vendors ye desk bechte hain, par buyers hichkichate hain (Rs 8,000 ke AI-receptionist pitch par koi interested reply nahi, ek owner: "Rs 2,000 bhi stretch hai").

---

## 3. Evidence, lens ke hisaab se (ek-ek line)

| Lens | Kya dekha | Sabse kaam ka number |
|---|---|---|
| A1 Paid-enquiry ads | Meta Ad Library (Apify), 31 city+specialty searches | 83 clinics; ~52% clinic advertisers WhatsApp button chunte hain; 72% ka WhatsApp ad 30 din se naya (Diwali se pehle ka burst); 135-330 statewide (assumption-based estimate) |
| A2 Patient reviews | 56 independent clinics ke Google reviews | 0.4% newest reviews me complaint; 36 complaints / 12 clinics, 72% sirf 4 clinics par, 2/3 "wait" ke (queue problem, messaging nahi); WhatsApp ka zikr 20,700 reviews me 4 baar (sab praise) |
| A3 Competitors + prices | vendor sites, ad library | software Rs 499-2,100; ConnectAI Rs 1,999; agencies Rs 3,000-8,000 (sirf seller price lists) |
| A4 Credible stats | trials, surveys | no-show ~23% worldwide (dental ~20%); Indian private clinic ka koi rate nahi (jo hai wo teaching clinics, 8-52%) |
| A5 Voice of customer | ~28 dentist posts (r/DentistryIndia, Feb-Oct 2026) | patients dard jaate hi gayab; dentists ka fix = advance payment / assistant ka call / Rs 4,000 per year software; Gujarat, skin, physio owners ki awaaz nahi mili |
| B1 + B2 Coaching benchmark | 214 ads, price lists | 22 institutes WhatsApp ads chalate hain (Mehsana 0); price ceiling ~Rs 6,000/month, mainstream Rs 1,700-3,000; pain evidence sirf vendor copy |

---

## 4. Offer aur angle (jo bolna hai / jo nahi)

**Lean desk:** automatic reply + enquiry capture (band hone par bhi), slot chunna, **EK** reminder 24 ghante pehle (confirm / reschedule), clinic ke liye ek simple list. Recall aur review request baad me paid add-on, non-promotional wording me, clinic ke apne number par, consent ke saath, templates me clinical detail nahi.

**Pehle touch ka angle - claim nahi, sawal:** "Clinic band hone par ye WhatsApp number kaun sambhalta hai?" (kyunki kisi ne ye nahi dikhaya ki clinic patients kho rahe hain). Doosri line: kam no-show (sabse proven, par copy karna sabse aasaan).

**Mat bolo:** "ek minute me reply", recall, reviews, AI, vendor percentages, website. (Owner ka website wala shak data se mel khata hai: 961 text reviews me 0 me site ka zikr, par koi Indian survey ise prove nahi karta.) Owner ke copy rules wahi: koi price / free / instant / every nahi, "your ads" tabhi jab page verified ho.

**Segment:** doctor-named clinics, 1-3 branches, high-value kaam ke liye WhatsApp ads (hair, skin / cosmetic, implants, ortho, physio packages).

---

## 5. Price

- **Desk: Rs 1,500-2,500 per month, setup Rs 0-1,000 (maaf kar do). Pilot: Rs 999-1,500, 30 din, UPI se upfront.**
- Basis: ConnectAI Rs 1,999 (+ onboarding Rs 1,000, add-ons Rs 500, 3 mahine minimum); clinic software Rs 499-2,100; Clinicia ~Rs 4,000 per year. Break-even clinic ke liye Rs 1,999 par: ~4 consultations (Rs 500) per month.
- **Saari prices sellers ki hain, kisi doctor ka invoice ya stated budget nahi mila.** Rs 3,000-8,000 + Rs 35,000-50,000 setup sirf seller price lists par hai, buyer evidence nahi: tabhi try karo jab koi clinic measured result dikhaye.
- **Pehle apna cost per clinic nikalo:** platform list price (Rs 1,500-3,000/month) + Meta fees (~Rs 350-600 for 2-chair clinic) poora margin kha sakte hain.

---

## 6. Leads kahan se

- **Meta Ad Library via Apify** (83 clinics ~US$0.80 me), Google Maps (non-advertisers; 48 top clinics me 12 ke paas wa.me link, 40% ke paas website nahi), aur hamara daily lead agent.
- **Shehar: Ahmedabad, Surat, Rajkot (+ Gandhinagar).** Mehsana me independent WhatsApp-ad clinic 0 (English city word se; Gujarati-script ads miss ho sakte hain).
- Realistic pehli list: **10-35 clinics** (83 me se ~30-40 doctor-named lagte hain, sirf 23 ke WhatsApp ads 30 din se purane, 11 ke 90 din se).
- **Doctor-direct number public data se verify nahi hota** - pehle reply me poochho ("kya ye Dr X ka number hai?").

---

## 7. Decisive test (dono reviewers ka mila hua, paise ka step zaroori)

Pass aur kill numbers bhejne se **pehle** likh lo. Sirf paisa count hota hai, "reply aaya" nahi.

### Arm A - warm, abhi shuru ho sakta hai (cold outreach nahi hai)
- **8 doctor-owners** (dental / skin-hair / physio) jinse tum khud mil sako ya voice note bhej sako (jaan-pehchaan, rishtedaar, dost; jo ads chalate hain ya WhatsApp number print karte hain wo behtar).
- Kya karna: 40-sec video dikhao -> 3 numbers poochho (WhatsApp enquiries per week; kitne 1 ghante se zyada wait karte ya unanswered rehte; no-show %) -> **30-din pilot, Rs 999 UPI se upfront** (day 30 par refundable). Rs 999 placeholder hai; price bolna tumhara call hai (outreach text me price nahi likhte).
- Doctor ko ek real channel (ad / Maps button / Instagram link) desk ke number par point karna hoga, warna measure karne ko kuch nahi bachta. Mana karna = friction, yes nahi.

### Arm B - cold, Labh Pancham (~13 Nov) ke baad
- **10 doctor-named, ad-running clinics** (Ahmedabad / Surat / Rajkot): human 1:1 WhatsApp, video + ek sawal, day 3 par ek nudge. Idealy 5 wo jo 30+ din se WhatsApp ads chala rahe hain aur 5 jinke public reviews me wait / unanswered call ki shikayat hai (reviews ka zikr kabhi nahi).
- Ye **channel** test karta hai, demand nahi. Log: kaun reply kiya (doctor / desk / agency / greeting), kitni der me, aur voice note doctor tak pahuncha ya nahi.
- Owner ke rules wahi: nothing sent without `OK <code>`, STOP final, koi fake patient enquiry nahi.

### Pass / kill
| | Rule |
|---|---|
| **PASS** (phir 30 cold clinics, acquisition cost + day-30 renewal Rs 1,500+ dekhne ke liye) | Arm A me 8 me se **>= 2 prepay**, aur kam se kam ek payer ke apne numbers (unanswered enquiries ya no-show x avg fee) se ~Rs 4,500/month risk me dikhe (target price ka 3x) |
| **KILL** (is offer, is price par) | **0 of 8 prepay** (agar friendly doctors 30% rate par paying hote, to 0/8 sirf ~6% chance se aata), ya 8 me se 5+ kahein ki 5 se kam enquiries per week aur 8% se kam no-show |
| **Undecided** | 1 of 8: 8 aur poochho, kuch build mat karo |
| **KILL NAHI** | Arm B me silence (0/10 sirf 26% se upar ke true reply rate ko rule-out karta hai), written "yes", ya staff ka "we cover it". Arm B me sirf desk / greeting replies aayein to ad numbers ko lead source se hatao, offer ko nahi |

Side benefit: har doctor ka apna last-7-days count = wo ek number jo kisi lens ko nahi mila (bina patient bane).

---

## 8. Coaching se compare

Fair fight nahi: coaching ko sirf ad count (B1) aur price benchmark (B2) mile, pain ya owner-voice lens nahi - isliye uska "1" = untested, refuted nahi. Jo hai uspe clinics aage (83 vs 22 advertisers, independent pain evidence, bada ticket); coaching ka price ceiling kam (~Rs 6,000), free tiers (Classplus Lite, Teachmint, FeeAlert free) aur Rs 0 resellers. **Coaching par switch mat karo.** Agar clinic test price par fail ho, to coaching ko usi tarah test karo: fee-reminder pitch 5 owners ko (6 institutes jinke WhatsApp ads 39+ din se chal rahe hain).

---

## 9. Risks

1. **Price squeeze:** wahi desk Rs 1,999 me bikta hai; Eka Care Gujarati-capable agent chala raha hai; Rs 499 software me reminders bundled. Features / Gujarati / dedicated number differentiator nahi.
2. **Galat insaan:** paying clinics me chains, desks, agency-run pages zyada; paying aur doctor-direct ka overlap sirf ~10 clinics ho sakta hai.
3. **Cold message ka track record:** campaign 1 me cold WhatsApp templates 2 of 7 delivered, 0 replies. Human 1:1, low volume, STOP final.
4. **Unit economics patli:** platform + Meta fees market price ke barabar; dedicated number = ads, Maps aur signage dobara point karna.
5. **Pain rare aur uneven:** 0.4% reviews, 72% complaints 4 clinics par, sabse badi shikayat "wait" (queue problem).
6. **Season:** Diwali ~8 Nov; ads ka 72% pre-Diwali burst, November me list patli ho sakti hai.
7. **Rules / trust:** doctors ko third-party servers aur bots ka darr; 14 Oct ka dental commission advisory promotion par; recall calls scam jaise lagte hain.

---

## 10. Research ki limits (isse bada mat samjho)

- Ye **research agents ke numbers** hain; maine inhe alag se dobara verify nahi kiya. Skeptic ne bhi A4, A5, B1, B2 poore nahi dekhe.
- Sab counts **lower bounds**; ek snapshot, Diwali se 10 din pehle; spend / reach hidden, to "paying" = "ad chal raha hai".
- Universe = ad-running clinics + top-ranked Google clinics, random independent clinics nahi; denominator kisi ne nahi gina.
- Classification (clinic / chain / agency, city by keyword) ek hi baar hui, second rater nahi.
- Jo cheez product bechta hai - clinic ka real first-reply time aur unanswered share - bina patient bane measure nahi ho saka, isliye har pain proof indirect hai.
- Rs 0 substitutes (WhatsApp Business ka greeting / away message / quick replies, Meta click-to-WhatsApp greeting) kisi ne price nahi kiye; hamare 27 Oct ke builder sends me 4 me se 2 ad numbers par greeting pehle se thi.
- Timing: 10-din ka cold test ~29 Oct se Diwali aur owner ke "5 Nov tak touches band" rule se takrata hai, isliye Arm B Diwali ke baad.

---

## 11. Hamare kaam par asar

| Cheez | Ab kya |
|---|---|
| Daily lead task (roz 9:20) | Chalta rahega; clinic campaign ka brief verdict ke hisaab se sudhara (lean offer, Ahmedabad / Surat / Rajkot, ads 30+ din, doctor-named, 1-3 branches) |
| 3 held Mehsana leads (M.K. Hi Tech, Goradwala, Uma) | Held rahenge: "website" framing + Mehsana + weak pay signal. Sirf Arm A me tab jab owner unhe jaanta ho |
| Clinic explainer video | Sirf **ek generic 40-sec video** (sawal wala angle), jab owner test ka "go" de; per-clinic video nahi |
| Clinic demo-bot flow / naya API number / code deploy | **PASS ke baad**, pehle nahi |
| Coaching | Switch nahi; clinic test fail ho to usi tarah alag test |
| Apna cost per clinic (BSP + Meta fees) | Quote se pehle nikalna hai |
