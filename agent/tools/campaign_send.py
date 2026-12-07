# -*- coding: utf-8 -*-
"""campaign_send.py - ek lead ko wave-1 template bhejne ka SAHI, dohraya ja sakne wala raasta (galat number / project na ho).
Lead ka project, slug, video leads.json (agent/pages) se aata hai; WhatsApp number lead entry ke business-published contacts se
(agent/state/campaigns/*.leads.entries.json). Asli bhejna wa.py / propose.py hi karte hain: unke saare guards (OK code, caps, window,
suppression, duplicate) yahan bhi lagte hain. Poora number kabhi print nahi hota.

  python agent/tools/campaign_send.py list                      kaun se leads taiyaar hain (page + video + WhatsApp number mila ya nahi)
  python agent/tools/campaign_send.py dry <key>                 wa.py send-template dry-run
  python agent/tools/campaign_send.py propose <key>             owner ko WhatsApp par exact message + OK code bhejta hai
  python agent/tools/campaign_send.py send <key> --approval CODE   OK milne ke baad asli send

<key> = leads.json ka key (pride, brij, nb, elenza). Template: iv_en_realestate_demo_v1 (English). Gujarati leads ke liye alag template banega.
Hamesha owner ke apne number ko pehle test karo: `--to-test` flag poore number ki jagah owner ka number (<OWNER_TEST_NUMBER>) lagata hai, baaki sab same.
Boss ka personal number (<BOSS_NUMBER>) kabhi nahi: yahan block hai."""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TEMPLATE = "iv_en_realestate_demo_v1"
OWNER_TEST = "91<OWNER_TEST_NUMBER>"
BLOCKED = ("<BOSS_NUMBER>",)                                  # the boss's PERSONAL number
SITE = "https://www.ivinfotech.com/assets/campaign/%s/video.mp4"


def mask(num):
    d = re.sub(r"\D", "", str(num))
    return "+%s ******%s" % (d[:2], d[-4:]) if len(d) >= 8 else "?"


def load_leads():
    cfg = json.loads((REPO / "agent" / "pages" / "leads.json").read_text(encoding="utf-8"))
    return {l["key"]: l for l in cfg["leads"]}


def load_entries():
    out = []
    for f in glob.glob(str(REPO / "agent" / "state" / "campaigns" / "*.leads.entries.json")):
        for e in json.loads(Path(f).read_text(encoding="utf-8")):
            if e.get("type") == "lead":
                out.append(e)
    return out


def entry_for(lead, entries):
    brand = lead["brand"].lower()
    project = lead["project"].lower()
    for e in entries:
        name = str(e.get("data", {}).get("name", "")).lower()
        if brand in name or project in name:
            return e
    return None


def pick_number(entry, prefer_last4=None):
    """(number digits, how sure we are it is a WhatsApp number). Prefers a number the business itself labels WhatsApp.
    prefer_last4 (leads.json `wa_last4`): when a lead publishes two WhatsApp numbers, take the one that ends in these 4 digits (e.g. the one that is also on their Facebook page)."""
    contacts = entry.get("data", {}).get("contacts") or []
    if prefer_last4:
        # Jis number ke aakhri 4 digits match karein wo pehle aaye; baaki ka order waisa hi (sorted stable hai)
        def ends_with_pref(c):
            found = re.search(r"\+?\d[\d \-]{8,16}\d", str(c.get("value", "")))
            digits = re.sub(r"\D", "", found.group(0)) if found else ""
            return 0 if digits.endswith(str(prefer_last4)) else 1
        contacts = sorted((c for c in contacts if isinstance(c, dict)), key=ends_with_pref)
    for kind, sure in (("whatsapp", "business-published WhatsApp number"), ("phone", "phone number (not labelled WhatsApp: may not be on WhatsApp)")):
        for c in contacts:
            if isinstance(c, dict) and c.get("kind") == kind:
                found = re.search(r"\+?\d[\d \-]{8,16}\d", str(c.get("value", "")))        # the FIRST number in the text ("+91 98... (wa.me/91...)" has two)
                digits = re.sub(r"\D", "", found.group(0)) if found else ""
                if len(digits) == 10:
                    digits = "91" + digits
                if len(digits) == 12 and digits.startswith("91") and not any(b in digits for b in BLOCKED):
                    return digits, sure
    return None, "no usable number"


def build_args(key, to_test):
    leads = load_leads()
    if key not in leads:
        sys.exit("unknown lead key %r (known: %s)" % (key, ", ".join(sorted(leads))))
    lead = leads[key]
    entry = entry_for(lead, load_entries())
    if to_test:
        number, how = OWNER_TEST, "OWNER TEST NUMBER"
    else:
        if entry is None:
            sys.exit("no lead entry found for %s in agent/state/campaigns" % lead["brand"])
        number, how = pick_number(entry, lead.get("wa_last4"))
        if not number:
            sys.exit("no usable WhatsApp/phone number for %s" % lead["brand"])
    lang = "en"
    args = ["--to", number, "--template", TEMPLATE, "--lang", lang,
            "--body-param", "%s team" % lead["brand"], "--body-param", lead.get("wa_project") or lead["project"],
            "--header-video-url", SITE % lead["slug"], "--url-suffix", lead["slug"],
            "--lead", ("Owner test: " if to_test else "") + lead["brand"]]
    return args, number, how, lead


def run(tool, sub, args):
    cmd = [sys.executable, str(HERE / tool), sub] + args
    return subprocess.call(cmd, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["list", "dry", "propose", "send"])
    ap.add_argument("key", nargs="?")
    ap.add_argument("--approval")
    ap.add_argument("--to-test", action="store_true", help="send to the owner's own number instead of the lead")
    a = ap.parse_args()
    if a.action == "list":
        entries = load_entries()
        for key, lead in load_leads().items():
            e = entry_for(lead, entries)
            number, how = pick_number(e, lead.get("wa_last4")) if e else (None, "no lead entry")
            page = "https://www.ivinfotech.com/campaign/" + lead["slug"]
            print("%-7s %-18s tier=%-6s number=%s (%s)\n        page %s" % (key, lead["project"], (e or {}).get("data", {}).get("hunger_tier", "?"), mask(number) if number else "-", how, page))
        return
    if not a.key:
        sys.exit("lead key needed")
    args, number, how, lead = build_args(a.key, a.to_test)
    print("lead=%s project=%s to=%s [%s]" % (lead["brand"], lead["project"], mask(number), how))
    if a.action == "dry":
        sys.exit(run("wa.py", "send-template", args))
    if a.action == "propose":
        reason = "wave %s: %s (Hungry lead, English). Video + landing page + automatic demo are ready." % (lead.get("wave", 1), lead["project"])
        state = Path(os.environ.get("AGENT_STATE_DIR") or (REPO / "agent" / "state"))
        extra = ["--no-notify"] if (state / "OWNER_QUIET").exists() else []      # owner-quiet mode: no WhatsApp to him; the chat shows the message
        sys.exit(run("propose.py", "wa-template", args + ["--reason", reason] + extra))
    if not a.approval:
        sys.exit("send needs --approval CODE (the owner's OK on WhatsApp)")
    sys.exit(run("wa.py", "send-template", args + ["--live", "--approval", a.approval]))


if __name__ == "__main__":
    main()
