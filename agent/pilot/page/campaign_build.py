# -*- coding: utf-8 -*-
"""Lead-specific landing page builder (Shree Infra / Riverview Heights).
Template + strings (EN) + generators -> dist/campaign/<slug>/index.html (static, ek file + assets).
Sirf public jaankari use hoti hai; testimonials/portfolio ivinfotech.com se asli (published) hain, koi invented nahi.
"""
import html, json, urllib.parse
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "dist" / "campaign" / "rh-7k3q9x"
OUT.mkdir(parents=True, exist_ok=True)

EN = dict(
    page_title="Riverview Heights: a free sample prepared for Shree Infra | Ivinfotech",
    page_desc="A free sample project page and lead board for Riverview Heights, prepared by Ivinfotech from public information.",
    hero_pill="Made for Shree Infra · Riverview Heights",
    hero_h1="Every <em>Riverview Heights</em> enquiry, tracked all the way to a site visit",
    hero_sub="If your ads send buyers to WhatsApp, here is what changes when each enquiry also lands on a project page and a lead board instead of a crowded chat list.",
    cta_wa="Reply YES for the free sample", cta_call="Call us", cta_how="See how it works", cta_sticky="Reply YES for the free sample",
    hd_today="Often today", hd_with="With the system", hd_t1="Enquiries buried in WhatsApp", hd_d1="Who got a call back?", hd_t2="Every enquiry has a status", hd_d2="Site visits scheduled, not forgotten",
    vid_eyebrow="Prefer to watch?", vid_h="Prefer to watch? A 22-second summary", vid_d="The same story in a short video. The voice is AI-generated.", vid_tr="Your Riverview Heights ads are working. But enquiries get lost in WhatsApp. Who called back? Who booked a visit? What if every enquiry had a home? A project page, an enquiry form, a lead board and scheduled site visits. A free sample page in about three working days. Reply YES on WhatsApp. No cost.",
    chip1="Free sample", chip2="No obligation", chip3="Built around your project",
    pv_eyebrow="A first look", pv_h2="Your Riverview Heights, as we would build it",
    pv_sub="Illustrative mock-ups using public information about the project. The names and enquiries shown are samples.",
    pv1_t="One project page", pv1_d="All phases, floor plans, location and a visit form on one link.",
    pv2_t="A simple lead board", pv2_d="Every enquiry with its source, status and next step.",
    pv3_t="WhatsApp auto-reply", pv3_d="The brochure and a visit-slot link within seconds.",
    mp_tag="Sample preview", mp_title="Riverview Heights", mp_loc="Mota Varachha, Surat", mp_c1_t="2 BHK", mp_c1_d="Floor plan · price on request",
    mp_c2_t="3 BHK", mp_c2_d="Floor plan · price on request", mp_note="RERA details shown only once a phase is registered",
    mp_f1="Your name", mp_f2="Mobile number", mp_f3="Preferred visit day", mp_btn="Schedule a site visit",
    mb_title="Enquiries: Riverview Heights", mb_new="New (2)", mb_called="Called (1)", mb_visit="Visit scheduled (1)",
    mb_c1="Sample · 3 BHK · Instagram ad", mb_c2="Sample · 2 BHK · WhatsApp", mb_c3="Sample · call back Sat 11 am", mb_c4="Sample · site visit Sun 5 pm",
    mb_sample="Sample data, not real enquiries.",
    wa_h="Riverview Heights · Enquiries", wa_q="Hi, I would like details of the 3 BHK at Riverview Heights.",
    wa_a="Thanks for your interest! Here is the brochure. Pick a convenient site-visit slot:", wa_link="📅 Choose a visit slot",
    wa_pick="Sunday, 5 pm", wa_conf="Scheduled ✅ Our team will meet you at the site office. Reply here to change the time.",
    nc_eyebrow="What we saw from public information", nc_h2="What we noticed about Riverview Heights",
    nc_sub="From public information about your project and ads. Nothing private.",
    nc1_t="Ads that open WhatsApp chats", nc1_d="Quick to reply to, hard to track by ad or buyer.",
    nc2_t="Five phases, one buyer", nc2_d="C, D, E2, F and Phase II: buyers should compare them in one place.",
    nc3_t="One link for every ad", nc3_d="A single project page that every ad and message can point to.",
    pf_eyebrow="Does this sound familiar?", pf_h2="Five small leaks that cost site visits",
    pf_sub="Each one is easy to fix once enquiries have a proper home.", lbl_problem="The leak", lbl_fix="The fix",
    p1_t="Enquiries get buried", p1_d="A new buyer writes at night and sits under dozens of unread chats.",
    f1_t="A lead board with reminders", f1_d="Every enquiry becomes a card with a status, and the team sees who needs a reply today.",
    p2_t="Nobody knows which ad worked", p2_d="Facebook, Instagram and reels all land in the same chat.",
    f2_t="Source tracking", f2_d="Each ad gets its own link, so every enquiry shows where it came from.",
    p3_t="Follow-ups depend on memory", p3_d="A notebook, or a promise to call back tomorrow.",
    f3_t="An automatic first reply", f3_d="The buyer gets the brochure and a visit link automatically, usually within seconds.",
    p4_t="Buyers can't compare phases", p4_d="Brochures are forwarded one by one and go out of date.",
    f4_t="One project page", f4_d="All phases, floor plans and location on one link you can use in every ad.",
    p5_t="Visits are arranged by phone tag", p5_d="Three calls just to fix one Sunday slot.",
    f5_t="Pick-a-slot visit scheduling", f5_d="Buyers choose a time; your team sees it on the board.",
    ba_eyebrow="Traditional way vs. with Ivinfotech", ba_h2="One enquiry, two very different days",
    ba_sub="An illustration of the same enquiry handled the usual way and with a project page and lead board.",
    col_today="Today", col_with="With the system",
    ba1_s="A buyer enquires at 10:42 pm", ba1_a="Sits among unread chats until morning.", ba1_b="Gets the brochure and a visit link in seconds.",
    ba2_s="Who is this buyer?", ba2_a="A saved number and a half-remembered note.", ba2_b="Name, BHK interest, source ad and phase on one card.",
    ba3_s="Follow-up", ba3_a="Depends on whoever remembers.", ba3_b="A reminder and a status for every lead.",
    ba4_s="Scheduling a site visit", ba4_a="Phone tag to fix a time.", ba4_b="The buyer picks a slot; the team sees it.",
    ba5_s="Launching Phase E2", ba5_a="A new brochure forwarded to everyone again.", ba5_b="One page, one link; RERA details added when issued.",
    ba6_s="Weekly review", ba6_a="Counting chats by hand.", ba6_b="A simple view by ad source and status.",
    gain_t1="Less chasing", gain_d1="Your team spends time on conversations, not on finding them.",
    gain_t2="Faster first reply", gain_d2="Buyers get an answer while their interest is fresh.",
    gain_t3="Clear pipeline", gain_d3="Enquiries, calls and visits in one place.",
    mk_eyebrow="Other ways to solve this", mk_h2="How Ivinfotech compares with the usual options",
    mk_sub="A good-faith, general comparison of typical setups as we understand them. Products, plans and freelancers vary widely, so please check with any vendor.",
    tab1="WhatsApp + Excel", tab2="Generic CRM", tab3="Template website builder", col_us="Ivinfotech", col_them="Typical option",
    crit1="Visit-first project page", crit2="Auto-reply and follow-up reminders", crit3="Source of every enquiry",
    crit4="Support after launch", crit5="Effort for your team", crit6="Help after launch",
    us1="A project page and visit scheduling built around site visits", us2="Brochure reply and follow-up reminders for your team",
    us3="Enquiries from your ad links and form show their source", us4="Support on WhatsApp and phone from the team that built it",
    us5="One short training session", us6="Direct WhatsApp and phone access to the team",
    
    
    
    
    
    
    wa1="Brochures forwarded one by one", wa2="Replies and reminders done by hand", wa3="Often unclear which ad it came from", wa4="Depends on your own staff",
    crm1="Often a general sales pipeline, not shaped around visits", crm2="Usually possible with setup or add-ons", crm3="Often possible with setup", crm4="Varies by plan",
    diy1="Page templates; visit scheduling is usually extra", diy2="Usually email notifications", diy3="Usually basic analytics", diy4="Help-centre articles are common",
    lg_full="Strong", lg_part="Partly", lg_none="Usually not",
    cs_eyebrow="Real projects, published results", cs_h2="Similar journeys we have already built",
    cs_sub="Not real estate, but related patterns: enquiry follow-up and self-service booking. Results as published on ivinfotech.com.",
    cs1_tag="Education · CRM + ERP", cs1_d="A custom institute ERP with an enquiry and follow-up CRM.", cs1_k1="+40% admission conversion", cs1_k2="-60% manual errors",
    cs2_tag="Services · Booking", cs2_d="Self-service booking across multiple barbers.", cs2_k1="100% self-service booking", cs2_k2="0 double-booking risk",
    cs_link="Read the case study", cs_note="Figures as published in our case studies on ivinfotech.com.",
    ts_eyebrow="In their words", ts_h2="What clients say about working with us",
    ts_note="Published on ivinfotech.com. Names and roles as shown there.",
    st_eyebrow="How it works", st_h2="Start small. See it before you decide.",
    s1_t="Free sample page", s1_d="We build a one-page Riverview Heights sample with your phases and a visit form, typically in about 3 working days.",
    s2_t="Connect your ads and WhatsApp", s2_d="If you like it, we point your ad links to the page and connect the enquiry form and the WhatsApp reply.",
    s3_t="A lead board for your team", s3_d="Your sales team gets a simple board and one short training session.",
    need_t="What we need from you", need_d="Project and phase names, a brochure, your logo and colours. That is all for the sample.",
    faq_eyebrow="Questions", faq_h2="Questions you may have",
    q1="Do we have to stop using WhatsApp?", a1="No. WhatsApp stays your main channel. We add a page and a board around it so nothing gets lost.",
    q2="How do you handle RERA?", a2="We show a phase's RERA number and QR only once its registration is issued, and we avoid booking claims before approval.",
    q3="Who owns the data?", a3="You own your enquiry data. If we host the lead board, we process it on your behalf and you can export or delete it at any time.",
    q4="What does it cost?", a4="The sample is free. If you want to go ahead, we share a clear quote before anything starts.",
    q5="What do you need to start?", a5="Your project and phase names, brochure, logo and colours. We take it from there.",
    cta_h2="Want to see your own Riverview Heights page?", cta_sub="Reply YES on WhatsApp and we will send the free sample. No cost, no obligation.",
    cta_wa2="Reply YES on WhatsApp",
    legal="This is an independent, unofficial sample prepared by Ivinfotech from publicly available information about Riverview Heights. It is not an advertisement for the project and is not affiliated with or endorsed by Shree Infra. Mock-ups use sample data; case-study results are as published in our portfolio. If you would rather not hear from us, reply STOP and we will not contact you again.",
)

HTML_KEYS = {"hero_h1"}
esc = lambda s: html.escape(s, quote=True)


def i(key, tag="span", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c}>{esc(EN[key])}</{tag}>'


# ---- generators ----
PROB = ["i-inbox", "i-ads", "i-memory", "i-phases", "i-phonetag"]
FIX = ["s-board", "s-source", "s-reply", "s-page", "s-visit"]
pf = []
for n in range(1, 6):
    wide = " wide" if n == 5 else ""
    pf.append(
        f'<article class="card pf rv{wide}"><div class="half bad"><svg class="pic" viewBox="0 0 120 120" aria-hidden="true"><use href="#{PROB[n-1]}"/></svg>'
        f'<div>{i("lbl_problem", "span", "tag")}{i(f"p{n}_t", "h3")}{i(f"p{n}_d", "p")}</div></div>'
        f'<div class="half good"><svg class="pic" viewBox="0 0 120 120" aria-hidden="true"><use href="#{FIX[n-1]}"/></svg>'
        f'<div>{i("lbl_fix", "span", "tag")}{i(f"f{n}_t", "h3")}{i(f"f{n}_d", "p")}</div></div></article>')

ba = []
for n in range(1, 5):
    ba.append(
        f'<article class="row rv">{i(f"ba{n}_s", "h3", "scn")}<div class="pair">'
        f'<div class="cell old"><svg aria-hidden="true"><use href="#c-x"/></svg><div>{i("col_today", "small")}{i(f"ba{n}_a")}</div></div>'
        f'<div class="cell new"><svg aria-hidden="true"><use href="#c-ok"/></svg><div>{i("col_with", "small")}{i(f"ba{n}_b")}</div></div></div></article>')

gain = "".join(f'<div class="gain rv"><span class="n">{k}</span><div>{i(f"gain_t{k}", "b")}{i(f"gain_d{k}")}</div></div>' for k in (1, 2, 3))

TABS = [("wa", "tab1", [0, 0, 0, 1]), ("crm", "tab2", [1, 1, 1, 1]), ("diy", "tab3", [1, 0, 1, 1])]
MARK = {0: "c-none", 1: "c-part", 2: "c-full"}
RATE = {0: "Usually not", 1: "Partly", 2: "Strong"}
tabs_html = "".join(
    f'<button type="button" role="tab" id="tab-{k}" aria-controls="mt-{k}" aria-selected="{"true" if n == 0 else "false"}">{i(lab)}</button>'
    for n, (k, lab, _) in enumerate(TABS))
mk = []
for n, (k, lab, rating) in enumerate(TABS):
    rows = []
    for r in range(1, 5):
        rows.append(
            f'<div class="mrow">{i(f"crit{r}", "h3")}<div class="mcells">'
            f'<div class="mc them"><svg aria-hidden="true"><use href="#{MARK[rating[r-1]]}"/></svg><div>{i("col_them", "small")}<span class="sr">{RATE[rating[r-1]]}: </span>{i(f"{k}{r}")}</div></div>'
            f'<div class="mc us"><svg aria-hidden="true"><use href="#c-full"/></svg><div>{i("col_us", "small")}<span class="sr">Strong: </span>{i(f"us{r}")}</div></div></div></div>')
    mk.append(f'<div class="mt rv" role="tabpanel" id="mt-{k}" aria-labelledby="tab-{k}"{"" if n == 0 else " hidden"}>{"".join(rows)}</div>')

CASES = [
    ("takshashila", "custom-institute-management-software-case-study", "Takshashila Institute", "Takshashila Institute case study visual"),
    ("salon", "salon-appointment-booking-website-development", "Rosenthal Barbershop", "Rosenthal Barbershop case study visual"),
]
cs = []
for n, (img, slug, name, alt) in enumerate(CASES, 1):
    cs.append(
        f'<article class="card cs rv"><img src="img/{img}.jpg" width="900" height="502" loading="lazy" alt="">'
        f'<div class="b">{i(f"cs{n}_tag", "span", "t")}<h3>{esc(name)}</h3>{i(f"cs{n}_d", "p")}'
        f'<div class="kpis">{i(f"cs{n}_k1", "b")}{i(f"cs{n}_k2", "b")}</div>'
        f'<a href="https://ivinfotech.com/portfolio/{slug}" target="_blank" rel="noopener">{i("cs_link")}<svg aria-hidden="true"><use href="#c-arrow"/></svg></a></div></article>')

QUOTES = [
    ("Managing inquiries and follow-ups is now super simple. The CRM system helped us increase admissions and stay organized. Highly recommended for any coaching institute.", "Mital Gelot", "Admin Manager, Takshashila Institute", "MG"),
    ("…my old CRM was having so many issues no one could identify. IV Infotech helped me a lot.", "Moksha Stocks", "Company, CRM and web development", "MS"),
    ("…This was our 2nd web-based project delivered by you guys and I am pleased with the efficiency in delivering the project as per our requirements. Appreciate the support & communication provided throughout the project making it seamless.", "JMA Salam", "Client", "JS"),
]
ts = "".join(
    f'<figure class="card tq rv"><svg class="q" aria-hidden="true"><use href="#c-quote"/></svg><blockquote>{esc(q)}</blockquote>'
    f'<figcaption class="who"><span class="av" aria-hidden="true">{ini}</span><div><b>{esc(n)}</b><span>{esc(r)}</span></div></figcaption></figure>'
    for q, n, r, ini in QUOTES)

STEPICO = ["s-page", "s-link", "s-board"]
steps = "".join(
    f'<div class="step rv"><div class="ic"><svg viewBox="0 0 120 120" aria-hidden="true"><use href="#{STEPICO[n-1]}"/></svg></div><div>{i(f"s{n}_t", "h3")}{i(f"s{n}_d", "p")}</div></div>'
    for n in (1, 2, 3))

faq = "".join(f'<details class="rv"><summary>{i(f"q{n}")}</summary>{i(f"a{n}", "p")}</details>' for n in range(1, 6))

# ---- assemble ----
wa_text = "Hi Ivinfotech, YES - please send the free Riverview Heights sample page."
page = (HERE / "campaign.template.html").read_text(encoding="utf-8")
page = page.replace("@@SPRITE@@", (HERE / "sprite.svg.html").read_text(encoding="utf-8"))
for token, val in (("@@PF@@", "".join(pf)), ("@@BA@@", "".join(ba)), ("@@GAIN@@", gain), ("@@TABS@@", tabs_html), ("@@MK@@", "".join(mk)),
                   ("@@CS@@", "".join(cs)), ("@@TS@@", ts), ("@@STEPS@@", steps), ("@@FAQ@@", faq)):
    page = page.replace(token, val)
page = page.replace("{{WA_URL}}", "https://wa.me/91<BOSS_NUMBER>?text=" + urllib.parse.quote(wa_text)).replace("{{MAIL_SUBJECT}}", urllib.parse.quote("Free Riverview Heights sample"))
for k, v in EN.items():
    page = page.replace("{{" + k + "}}", v if k in HTML_KEYS else esc(v))
assert "{{" not in page and "@@" not in page, [x for x in ("{{", "@@") if x in page]
(OUT / "index.html").write_text(page, encoding="utf-8")
print("built", len(page) // 1024, "KB")
