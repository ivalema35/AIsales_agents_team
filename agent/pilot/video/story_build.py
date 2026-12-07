# -*- coding: utf-8 -*-
"""Storybook explainer (Hindi) ke liye: characters (SVG) + 8 scene stills + captions -> story.html.
Characters: Rahul (khareedaar), Patel ji (builder), IV (helper mascot). Style: flat vector, landing page ke brand colours.
Claims landing page se match: enquiry WhatsApp me dab jaati hai; auto-reply brochure + visit link; lead board status+source; free sample ~3 working days; no obligation.
RERA/E2 registration ka koi daava nahi; 'scheduled' (booked nahi).
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "dist" / "story"
OUT.mkdir(parents=True, exist_ok=True)

SKIN_R, SKIN_P = "#F1C29B", "#E2AE86"
INK = "#1E1E2C"


def face(mood, cx=120, cy=118):
    """mood: neutral | worried | happy | surprised | sad"""
    eyes = {
        "neutral": f'<circle cx="{cx-24}" cy="{cy}" r="6" fill="{INK}"/><circle cx="{cx+24}" cy="{cy}" r="6" fill="{INK}"/>',
        "worried": f'<circle cx="{cx-24}" cy="{cy}" r="6.5" fill="{INK}"/><circle cx="{cx+24}" cy="{cy}" r="6.5" fill="{INK}"/><circle cx="{cx-22}" cy="{cy-2}" r="2" fill="#fff"/><circle cx="{cx+26}" cy="{cy-2}" r="2" fill="#fff"/>',
        "happy": f'<path d="M{cx-32} {cy+2} q8 -12 16 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M{cx+16} {cy+2} q8 -12 16 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
        "surprised": f'<circle cx="{cx-24}" cy="{cy}" r="9" fill="#fff" stroke="{INK}" stroke-width="3"/><circle cx="{cx-24}" cy="{cy}" r="4" fill="{INK}"/><circle cx="{cx+24}" cy="{cy}" r="9" fill="#fff" stroke="{INK}" stroke-width="3"/><circle cx="{cx+24}" cy="{cy}" r="4" fill="{INK}"/>',
        "sad": f'<circle cx="{cx-24}" cy="{cy+2}" r="6" fill="{INK}"/><circle cx="{cx+24}" cy="{cy+2}" r="6" fill="{INK}"/>',
    }[mood]
    brows = {
        "neutral": f'<path d="M{cx-36} {cy-18} h20 M{cx+16} {cy-18} h20" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
        "worried": f'<path d="M{cx-36} {cy-14} l20 -10 M{cx+16} {cy-24} l20 10" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
        "happy": f'<path d="M{cx-36} {cy-20} q10 -8 20 0 M{cx+16} {cy-20} q10 -8 20 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
        "surprised": f'<path d="M{cx-36} {cy-26} q10 -8 20 0 M{cx+16} {cy-26} q10 -8 20 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
        "sad": f'<path d="M{cx-36} {cy-12} l20 -10 M{cx+16} {cy-22} l20 10" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
    }[mood]
    mouth = {
        "neutral": f'<path d="M{cx-14} {cy+38} h28" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
        "worried": f'<path d="M{cx-18} {cy+42} q6 -10 12 0 q6 10 12 0 q6 -10 12 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
        "happy": f'<path d="M{cx-26} {cy+30} q26 34 52 0 z" fill="#fff" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><path d="M{cx-14} {cy+44} q14 10 28 0" stroke="#E5707A" stroke-width="4" fill="none"/>',
        "surprised": f'<ellipse cx="{cx}" cy="{cy+42}" rx="10" ry="13" fill="#7A2E3A" stroke="{INK}" stroke-width="4"/>',
        "sad": f'<path d="M{cx-18} {cy+48} q18 -22 36 0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>',
    }[mood]
    extra = ""
    if mood == "worried":
        extra = f'<path d="M{cx+52} {cy-30} q8 14 0 22 q-8 -8 0 -22z" fill="#8EC9F5"/>'   # paseene ki boond
    return brows + '<g class="eyes">' + eyes + '</g>' + mouth + extra   # eyes group: animation me blink ke liye


def phone(screen="#25D366", x=150, y=210, rot=-8, glow=True):
    g = f'<circle cx="{x+32}" cy="{y+54}" r="90" fill="{screen}" opacity=".18"/>' if glow else ""
    return (g + f'<g transform="translate({x} {y}) rotate({rot})"><rect width="66" height="112" rx="11" fill="#0F172A"/>'
            f'<rect x="5" y="7" width="56" height="98" rx="7" fill="{screen}" opacity=".92"/></g>')


def rahul(mood="neutral", with_phone=True, screen="#CFE0FF", w=240):
    body = (f'<svg viewBox="0 0 240 320" width="{w}" style="overflow:visible" xmlns="http://www.w3.org/2000/svg">'
            f'<path d="M14 320 C14 250 58 206 120 206 C182 206 226 250 226 320Z" fill="#4F7CFF"/>'
            f'<path d="M98 208 L120 240 L142 208Z" fill="{SKIN_R}"/><rect x="104" y="166" width="32" height="40" rx="14" fill="#E0AC84"/>'
            f'<circle cx="64" cy="124" r="11" fill="{SKIN_R}"/><circle cx="176" cy="124" r="11" fill="{SKIN_R}"/>'
            f'<ellipse cx="120" cy="118" rx="55" ry="60" fill="{SKIN_R}"/>'
            f'<path d="M62 104 C56 48 100 36 126 38 C160 38 184 62 178 108 C168 86 142 78 120 80 C96 82 74 90 62 104Z" fill="{INK}"/>'
            + face(mood) + (phone(screen) if with_phone else "") +
            ('<ellipse cx="156" cy="296" rx="15" ry="11" fill="%s"/>' % SKIN_R if with_phone else "") + '</svg>')
    return body


def patel(mood="neutral", with_phone=True, screen="#CFE0FF", w=250):
    body = (f'<svg viewBox="0 0 240 320" width="{w}" style="overflow:visible" xmlns="http://www.w3.org/2000/svg">'
            f'<path d="M14 320 C14 250 58 206 120 206 C182 206 226 250 226 320Z" fill="#F1ECE0"/>'
            f'<path d="M70 320 L96 214 L120 250 L144 214 L170 320Z" fill="#2B3A67"/>'
            f'<path d="M98 208 L120 242 L142 208Z" fill="{SKIN_P}"/><rect x="104" y="166" width="32" height="40" rx="14" fill="#D49D76"/>'
            f'<circle cx="64" cy="126" r="11" fill="{SKIN_P}"/><circle cx="176" cy="126" r="11" fill="{SKIN_P}"/>'
            f'<ellipse cx="120" cy="120" rx="55" ry="60" fill="{SKIN_P}"/>'
            f'<path d="M66 108 C62 80 82 62 120 60 C158 62 178 80 174 108 C170 90 148 78 120 78 C92 78 70 90 66 108Z" fill="#9EA2B0"/>'
            + face(mood, 120, 120) +
            f'<path d="M92 152 Q120 140 148 152 Q138 166 120 158 Q102 166 92 152Z" fill="#3A3A44"/>'
            f'<rect x="76" y="104" width="38" height="28" rx="12" fill="none" stroke="#3A3A44" stroke-width="4"/><rect x="126" y="104" width="38" height="28" rx="12" fill="none" stroke="#3A3A44" stroke-width="4"/><path d="M114 116 h12" stroke="#3A3A44" stroke-width="4"/>'
            + (phone(screen, 150, 214, -8) + f'<ellipse cx="156" cy="296" rx="15" ry="11" fill="{SKIN_P}"/>' if with_phone else "") + '</svg>')
    return body


def iv(mood="happy", wave=True, w=230):
    eye = {
        "happy": '<path d="M70 120 q10 -14 20 0 M110 120 q10 -14 20 0" stroke="#22D3EE" stroke-width="7" fill="none" stroke-linecap="round"/>',
        "think": '<circle cx="80" cy="118" r="9" fill="#22D3EE"/><circle cx="120" cy="118" r="9" fill="#22D3EE"/>',
    }[mood]
    arm = ('<g transform="rotate(-35 178 150)"><rect x="168" y="96" width="22" height="64" rx="11" fill="#2F55F4"/><circle cx="179" cy="94" r="14" fill="#7FA0FF"/></g>' if wave
           else '<rect x="168" y="130" width="22" height="64" rx="11" fill="#2F55F4"/>')
    return (f'<svg viewBox="0 0 220 260" width="{w}" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="ivg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2F55F4"/><stop offset="1" stop-color="#22D3EE"/></linearGradient></defs>'
            f'<line x1="100" y1="30" x2="100" y2="58" stroke="#2F55F4" stroke-width="6"/><circle cx="100" cy="26" r="11" fill="#FFB020"/>'
            f'<rect x="22" y="56" width="156" height="150" rx="56" fill="url(#ivg)"/>'
            f'<rect x="44" y="84" width="112" height="76" rx="30" fill="#0B1020"/><g class="eyes">' + eye + '</g>' +
            '<path d="M82 142 q18 16 36 0" stroke="#22D3EE" stroke-width="6" fill="none" stroke-linecap="round"/>'
            '<rect x="12" y="130" width="22" height="64" rx="11" fill="#2F55F4"/>' + arm +
            '<circle cx="100" cy="186" r="15" fill="#fff"/><text x="100" y="192" text-anchor="middle" font-size="16" font-weight="900" fill="#2F55F4" font-family="Segoe UI,Arial,sans-serif">iv</text>'
            '<rect x="56" y="204" width="34" height="30" rx="12" fill="#2F55F4"/><rect x="110" y="204" width="34" height="30" rx="12" fill="#2F55F4"/></svg>')


def bubble(text, kind="out", style="", w=None):
    cls = "bub " + kind
    return f'<div class="{cls}" style="{style}">{text}</div>'


CSS = """
*{box-sizing:border-box;margin:0}
html,body{background:#0b1020;font-family:"Nirmala UI","Segoe UI",system-ui,sans-serif}
.sc{position:relative;width:720px;height:1280px;overflow:hidden;color:#fff;margin:0 auto}
.night{background:radial-gradient(600px 500px at 80% 0%,rgba(34,211,238,.25),transparent 60%),radial-gradient(700px 600px at 0% 100%,rgba(47,85,244,.5),transparent 60%),#0b1020}
.day{background:linear-gradient(180deg,#F6F4EF,#E7EEFF);color:#0b1020}
.cap{position:absolute;left:36px;right:36px;bottom:70px;text-align:center;font-weight:800;font-size:46px;line-height:1.38;color:#fff;background:rgba(11,16,32,.82);border-radius:30px;padding:24px 22px;box-shadow:0 20px 50px rgba(0,0,0,.35)}
.day .cap{background:rgba(11,16,32,.88)}
.cap em{font-style:normal;color:#22D3EE}
.cap b{color:#FFB020;font-weight:900}
.cap small{display:block;font-size:26px;font-weight:700;color:rgba(255,255,255,.75);margin-top:6px}
.tag{position:absolute;top:44px;left:36px;font-size:24px;font-weight:800;letter-spacing:.04em;background:rgba(255,255,255,.14);border:1.5px solid rgba(255,255,255,.3);border-radius:999px;padding:10px 22px}
.day .tag{background:#fff;border-color:#D6DCF0;color:#1F3FC4}
.chars{position:absolute}
.bub{position:absolute;font-size:30px;font-weight:700;line-height:1.3;padding:16px 22px;border-radius:26px;max-width:380px;color:#0b1020;box-shadow:0 10px 26px rgba(0,0,0,.22)}
.bub.out{background:#D9FDD3;border-bottom-right-radius:6px}.bub.in{background:#fff;border-bottom-left-radius:6px}
.bub .lnk{display:block;margin-top:8px;background:#F0F4FF;border-radius:12px;padding:8px 12px;color:#1F3FC4;font-weight:800;font-size:26px}
.phoneUI{position:absolute;width:420px;border-radius:44px;background:#fff;border:12px solid #0b1020;overflow:hidden;box-shadow:0 30px 70px rgba(0,0,0,.45);color:#0b1020}
.phoneUI .hd{background:#0F6B45;color:#fff;font-weight:800;font-size:28px;padding:30px 20px 14px}
.row{display:flex;gap:12px;align-items:center;padding:14px 16px;border-bottom:1px solid #EDF0F7;font-size:25px;font-weight:700}
.row i{width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,#cfd8ff,#9fb4ff);flex:none}
.row span{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.row u{text-decoration:none;min-width:34px;height:34px;border-radius:17px;background:#25D366;color:#fff;font-size:20px;font-weight:800;display:grid;place-items:center;padding:0 8px}
.row.hl{background:#FFF4D6;outline:3px solid #FFB020}
.badge99{position:absolute;background:#E5484D;color:#fff;font-weight:900;font-size:56px;border-radius:44px;padding:4px 28px 10px;box-shadow:0 14px 34px rgba(229,72,77,.5)}
.q{position:absolute;font-size:96px;font-weight:900;color:#E5484D}
.card{position:absolute;background:#fff;border:2px solid #D6DCF0;border-radius:24px;padding:16px 20px;font-size:28px;font-weight:800;color:#0b1020;box-shadow:0 14px 34px rgba(11,16,32,.18)}
.card small{display:block;font-size:22px;color:#586079;font-weight:700}
.col{position:absolute;top:0;width:128px;background:#F1F4FF;border-radius:16px;padding:8px}
.col h5{font-size:20px;color:#fff;border-radius:999px;padding:3px 10px;margin-bottom:8px;text-align:center}
.mini{background:#fff;border:1.5px solid #D6DCF0;border-radius:10px;padding:6px 8px;font-size:17px;margin-bottom:6px;font-weight:700;color:#0b1020}
.mini.ok{background:#E8F7EE;border-color:#16A34A}
.btn{position:absolute;background:#0B7F39;color:#fff;font-weight:900;font-size:40px;border-radius:26px;padding:20px 40px;box-shadow:0 20px 40px rgba(11,127,57,.5)}
.pill3{position:absolute;display:flex;gap:10px}
.pill3 span{background:#fff;color:#1F3FC4;font-weight:900;font-size:28px;border-radius:999px;padding:12px 22px;border:2px solid #C5D0FF}
"""


def scene(cls, inner, cap, tag=""):
    t = f'<div class="tag">{tag}</div>' if tag else ""
    return f'<section class="sc {cls}">{t}{inner}<div class="cap">{cap}</div></section>'


S = []
# 1. raat, khareedaar ne ad se WhatsApp kiya
S.append(scene("night",
    '<div class="card" style="top:150px;right:36px;width:300px;transform:rotate(5deg)"><small>Sponsored</small>Riverview Heights<small>Mota Varachha, Surat</small></div>'
    '<div style="position:absolute;left:36px;top:130px;font-size:130px">🌙</div>'
    '<div class="chars" style="left:60px;top:420px">' + rahul("neutral", True, "#25D366", 330) + '</div>'
    + bubble("3 BHK की details चाहिए 🙏", "out", "left:300px;top:380px"),
    "रात <em>10:42</em> बजे एक खरीदार ने आपके ad से <em>WhatsApp</em> किया", "1 · रात का enquiry"))
# 2. builder ke WhatsApp me dab gaya
S.append(scene("night",
    '<div class="phoneUI" style="left:150px;top:90px"><div class="hd">WhatsApp</div>'
    '<div class="row"><i></i><span>Family Group</span><u>24</u></div><div class="row"><i></i><span>Society Group</span><u>58</u></div>'
    '<div class="row"><i></i><span>Supplier – cement</span><u>9</u></div><div class="row"><i></i><span>Sales team</span><u>31</u></div>'
    '<div class="row hl"><i></i><span>नया नंबर: 3 BHK की details…</span><u>1</u></div><div class="row"><i></i><span>Brokers Group</span><u>41</u></div><div class="row"><i></i><span>Site engineer</span><u>12</u></div></div>'
    '<div class="badge99" style="left:420px;top:60px">99+</div><div class="q" style="left:80px;top:420px">?</div><div class="q" style="left:590px;top:520px;font-size:70px">?</div>'
    '<div class="chars" style="left:250px;top:640px">' + patel("worried", False, w=230) + '</div>',
    "आपके WhatsApp में पहले से दर्जनों chats हैं… वो message <b>नीचे दब गया</b>", "2 · enquiry दब गई"))
# 3. jawab nahi, khareedaar gaya
S.append(scene("night",
    '<div style="position:absolute;left:36px;top:120px;font-size:96px">⏰</div><div style="position:absolute;left:170px;top:140px;font-size:44px;font-weight:900">सुबह तक कोई जवाब नहीं</div>'
    '<div class="chars" style="left:20px;top:380px">' + rahul("sad", True, "#CFE0FF", 330) + '</div>'
    '<div class="card" style="left:380px;top:420px;width:300px"><small>किसी और का project</small>✔ Brochure भेज दिया</div>'
    '<div style="position:absolute;left:420px;top:620px;font-size:90px">🏢</div>',
    "जवाब देर से मिला तो खरीदार <b>अक्सर किसी और के पास</b> चला जाता है", "3 · नतीजा"))
# 4. IV aata hai
S.append(scene("day",
    '<div class="chars" style="left:230px;top:90px">' + iv("happy", True, 260) + '</div>'
    '<div class="pill3" style="left:40px;top:430px"><span>Project page</span><span>Lead board</span></div><div class="pill3" style="left:120px;top:510px"><span>WhatsApp auto-reply</span></div>'
    '<div class="chars" style="left:70px;top:640px">' + patel("neutral", False, w=215) + '</div><div class="chars" style="left:430px;top:650px">' + rahul("neutral", False, w=200) + '</div>',
    "ऐसा होना <em>ज़रूरी नहीं</em><small>Ivinfotech के साथ हर enquiry को मिलता है एक ठिकाना</small>", "4 · हल"))
# 5. auto-reply
S.append(scene("day",
    '<div class="chars" style="left:20px;top:330px">' + rahul("happy", True, "#25D366", 300) + '</div>'
    + bubble("3 BHK की details चाहिए 🙏", "out", "left:300px;top:150px")
    + bubble("धन्यवाद! 🙏 Brochure यह रहा। Visit का समय चुनिए:<span class='lnk'>📅 Visit का समय चुनें</span>", "in", "left:260px;top:300px;max-width:420px"),
    "enquiry आते ही <em>brochure और visit link</em> अपने-आप<small>आमतौर पर कुछ ही सेकंड में</small>", "5 · तुरंत जवाब"))
# 6. lead board
S.append(scene("day",
    '<div style="position:absolute;left:40px;top:90px;width:640px;height:480px;background:#fff;border:12px solid #0b1020;border-radius:36px;padding:18px;overflow:hidden">'
    '<div style="font-size:30px;font-weight:900;margin-bottom:12px">Riverview Heights · Enquiries</div>'
    '<div style="position:relative;height:380px">'
    '<div class="col" style="left:0;top:0;width:190px;height:370px"><h5 style="background:#2F55F4;font-size:24px">नया (2)</h5><div class="mini" style="font-size:21px">राहुल · 3 BHK<br><span style="color:#586079">Instagram ad</span></div><div class="mini" style="font-size:21px">नेहा · 2 BHK<br><span style="color:#586079">WhatsApp</span></div></div>'
    '<div class="col" style="left:206px;top:0;width:190px;height:370px"><h5 style="background:#E08A00;font-size:24px">Call हुआ (1)</h5><div class="mini" style="font-size:21px">अमित · 3 BHK<br><span style="color:#586079">कल 11 बजे</span></div></div>'
    '<div class="col" style="left:412px;top:0;width:190px;height:370px"><h5 style="background:#16A34A;font-size:24px">Visit तय (1)</h5><div class="mini ok" style="font-size:21px">सेजल · 3 BHK<br><span style="color:#0B6A30">रवि 5 बजे ✔</span></div></div></div></div>'
    '<div class="chars" style="left:240px;top:640px">' + patel("happy", False, w=230) + '</div>',
    "हर enquiry का <em>status और source</em> एक ही जगह<small>कौन-सा ad चला — पता चलता है</small>", "6 · एक जगह सब"))
# 7. fayde + proof
S.append(scene("day",
    '<div class="pill3" style="left:40px;top:110px"><span>कम दौड़-भाग</span></div><div class="pill3" style="left:120px;top:195px"><span>तेज़ पहला जवाब</span></div><div class="pill3" style="left:60px;top:280px"><span>साफ़ pipeline</span></div>'
    '<div class="chars" style="left:30px;top:380px">' + patel("happy", False, w=190) + '</div><div class="chars" style="left:260px;top:400px">' + iv("happy", True, 170) + '</div><div class="chars" style="left:480px;top:380px">' + rahul("happy", False, w=180) + '</div>'
    '<div class="card" style="left:50px;top:700px;width:620px;font-size:26px"><small>इसी तरह की enquiry-follow-up का काम</small>Takshashila Institute: admission conversion <span style="color:#0B7F39">+40%</span><small>*हमारे published case study के अनुसार</small></div>',
    "आपकी टीम का समय <em>बातचीत</em> में लगे, chats ढूँढने में नहीं", "7 · फ़ायदा"))
# 8. CTA
S.append(scene("night",
    '<div class="chars" style="left:60px;top:300px">' + iv("happy", True, 260) + '</div><div class="chars" style="left:330px;top:340px">' + patel("happy", False, w=300) + '</div>'
    '<div style="position:absolute;left:36px;right:36px;top:110px;text-align:center;font-size:62px;font-weight:900;line-height:1.2">Riverview Heights का<br><span style="color:#22D3EE">FREE</span> sample page</div>'
    '<div class="btn" style="left:120px;top:760px">WhatsApp पर YES लिखिए</div>',
    "बिना खर्च · बिना बंधन<small>लगभग 3 working days में आपका sample</small>", "8 · अगला कदम"))

html = f'<!doctype html><html lang="hi"><meta charset="utf-8"><title>storyboard</title><style>{CSS}</style><body>' + "".join(S) + "</body></html>"
(OUT / "story.html").write_text(html, encoding="utf-8")
print("story.html ->", OUT)
