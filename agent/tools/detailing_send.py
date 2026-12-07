# -*- coding: utf-8 -*-
"""detailing_send.py - detailing template ko EK lead ko bhejne ka safe helper (wa.py / propose.py ke upar patla layer).
Kyun: send-template me owner ka OK code API call se PEHLE kharch hota hai; galat --lang, params me newline, galat link ya number = code burn.
Yahan sab ek jagah fixed hai: template iv_detailing_video_hi_v1, --lang hi, header video ka public link, params agent/state/detailing_wa/params.json se,
number console ki lead entries se (kabhi print nahi hota; boss ka <BOSS_NUMBER> mana hai).
  python agent/tools/detailing_send.py list                      # leads + status (HOLD wale bhi)
  python agent/tools/detailing_send.py propose <key|krishna>     # owner ke liye approval code banata hai (kisi ko message nahi jata, --no-notify)
  python agent/tools/detailing_send.py send <key> --approval CODE   # SIRF owner ke OK ke baad: asli send (wa.py send-template --live)
<key> = params.json ka key ya uska koi hissa (jaise 'krishna', 'walker', 'rrr'). Ek brand = ek message; Gate-1 me jisko owner khud message kar chuka ho use mat bhejo."""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WA = REPO / "agent" / "tools" / "wa.py"
PROPOSE = REPO / "agent" / "tools" / "propose.py"
PARAMS = REPO / "agent" / "state" / "detailing_wa" / "params.json"
ENTRIES = REPO / "agent" / "state" / "campaigns" / "detailing-studios-gujarat.leads.entries.json"
TEMPLATE, LANG = "iv_detailing_video_hi_v1", "hi"
VIDEO_URL = "https://www.ivinfotech.com/assets/campaign/det-studios-v1-k7q3x9/detailing_hi_v1.mp4"
BOSS = "<BOSS_NUMBER>"


def load():
    params = {p["key"]: p for p in json.loads(PARAMS.read_text(encoding="utf-8"))["leads"]}
    phones, allp = {}, {}
    for e in json.loads(ENTRIES.read_text(encoding="utf-8")):
        cs = [re.sub(r"\D", "", c.get("value", "")) for c in (e["data"].get("contacts") or []) if c.get("kind") == "phone"]
        cs = [d[-10:] for d in cs if len(d) >= 10]
        phones[e["key"]] = cs[0] if cs else ""
        allp[e["key"]] = cs                      # pehla = jis par pehle template gaya; baaki = baad me mile alternative numbers
    return params, phones, allp


def pick(params, token):
    hits = [k for k in params if token.lower() in k.lower()]
    if len(hits) != 1:
        sys.exit("key '%s' matches %s: give a unique part of the key" % (token, hits or "nothing"))
    return hits[0]


def checks(row, number):
    problems = []
    if not re.fullmatch(r"[6-9]\d{9}", number or ""):
        problems.append("no valid Indian mobile number in the lead entry")
    if number == BOSS[-10:] or BOSS in (number or ""):
        problems.append("boss personal number is blocked")
    v = row["body_params"]
    if len(v) != 2:
        problems.append("need exactly 2 body params")
    for x in v:
        if not x.strip() or re.search(r"[\n\r\t]|\s{5,}|\{\{|https?://|\"|​", x) or len(x) > 150:
            problems.append("bad param (newline / tab / 5 spaces / quote / link / empty / too long): %r" % x[:40])
    st = str(row.get("status", ""))
    if st.upper().startswith("HOLD"):
        problems.append("lead is on HOLD: " + st)
    return problems


def argv_for(row, number, extra, label=None):
    v = row["body_params"]
    return ["--to", "91" + number, "--template", TEMPLATE, "--lang", LANG, "--body-param", v[0], "--body-param", v[1], "--header-video-url", VIDEO_URL, "--lead", label or row["brand_short"]] + extra


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("list", "propose", "send"):
        sys.exit(__doc__)
    params, phones, allp = load()
    if sys.argv[1] == "list":
        for k, r in params.items():
            print("%-60s %-24s %-9s %s" % (k, r["brand_short"], r.get("slot_code"), str(r.get("status"))[:60]))
        return
    key = pick(params, sys.argv[2] if len(sys.argv) > 2 else "")
    row, number, label = params[key], phones.get(key, ""), None
    if "--to-last4" in sys.argv:                  # alternative number (owner: "direct owner ko jaye, bot ko nahi")
        l4 = sys.argv[sys.argv.index("--to-last4") + 1]
        hit = [n for n in allp.get(key, []) if n.endswith(l4) and n != phones.get(key)]
        if len(hit) != 1:
            sys.exit("--to-last4 %s: need exactly one ALTERNATIVE number ending so in the lead entry (found %d)" % (l4, len(hit)))
        number, label = hit[0], row["brand_short"] + " (2nd number)"
    problems = checks(row, number)
    if problems:
        sys.exit("BLOCKED: " + "; ".join(problems))
    env = {"PYTHONIOENCODING": "utf-8"}
    import os
    env = {**os.environ, **env}
    if sys.argv[1] == "propose":
        reason = "First-touch of the approved detailing template to %s (slot %s), company number, one lead only; send-day check done by the operator." % (row["brand_short"], row.get("slot_code"))
        cmd = [sys.executable, str(PROPOSE), "wa-template"] + argv_for(row, number, ["--reason", reason, "--no-notify"], label)
    else:
        if "--approval" not in sys.argv:
            sys.exit("send needs --approval CODE (the owner's OK code)")
        code = sys.argv[sys.argv.index("--approval") + 1]
        cmd = [sys.executable, str(WA), "send-template"] + argv_for(row, number, ["--live", "--approval", code], label)
    sys.exit(subprocess.run(cmd, env=env, cwd=str(REPO)).returncode)


if __name__ == "__main__":
    main()
