#!/usr/bin/env python3
"""maps_leads_to_entries.py - turn Maps-list candidates into console entries + send params (detailing campaign).

Input: a JSON list written by the daily-leads run, one object per qualified lead:
  {"name": "Gujju Car Spa", "short": "Gujju Car Spa", "city": "Gandhinagar", "phone": "078620 35430",
   "rating": "4.9", "reviews": 144, "slot": "c" (default), "website_host": "" (for slot a-instagram: "instagram.com")}
Grade: B = 100+ reviews and rating >= 4.4, else C (change by hand if you know better).

  python agent/tools/maps_leads_to_entries.py candidates.json <date YYYY-MM-DD>            # dry run: prints what it would do
  python agent/tools/maps_leads_to_entries.py candidates.json <date YYYY-MM-DD> --apply    # writes the files below

--apply writes: agent/state/campaigns/detailing-studios-gujarat.leads_maps_<date>.entries.json (push it with
  bash agent/deploy/vps_run.sh agent/deploy/vps_console_push.sh <that file> agent/tools/console.py),
appends the leads to agent/state/campaigns/detailing-studios-gujarat.leads.entries.json (number lookup of detailing_send.py),
appends send entries to agent/state/detailing_wa/params.json (slots c / a-instagram only) and the names to agent/state/daily_leads/seen.txt.
Nothing is pushed or sent. Leads already known (same name, letters only) are skipped.
"""
import glob
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CAMP = REPO / "agent" / "state" / "campaigns"
PARAMS = REPO / "agent" / "state" / "detailing_wa" / "params.json"
SEEN = REPO / "agent" / "state" / "daily_leads" / "seen.txt"
LOOKUP = CAMP / "detailing-studios-gujarat.leads.entries.json"


def squash(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    apply = "--apply" in sys.argv
    if len(args) != 2:
        print(__doc__)
        return 2
    cand = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    day = args[1]
    known = set()
    for f in glob.glob(str(CAMP / "*entries.json")):
        try:
            for e in json.loads(Path(f).read_text(encoding="utf-8")):
                known.add(squash(e["data"].get("name", "")))
        except Exception:
            pass
    if SEEN.exists():
        known |= {squash(x) for x in SEEN.read_text(encoding="utf-8").splitlines() if x.strip()}
    params = json.loads(PARAMS.read_text(encoding="utf-8"))
    dic = params["dictionary"]
    order = max(l["order"] for l in params["leads"])
    refs = {}
    for l in params["leads"]:
        refs.setdefault(l.get("slot_code"), l)
    entries, new_params, skipped = [], [], []
    for c in cand:
        name = c["name"]
        if squash(name) in known:
            skipped.append(name)
            continue
        slot = c.get("slot", "c")
        if slot not in ("c", "a-instagram") or slot not in dic or slot not in refs:
            skipped.append(name + " (slot " + slot + " has no template sentence yet)")
            continue
        short = c.get("short") or name
        phone = "+91 " + re.sub(r"^0", "", str(c["phone"]).strip())
        reviews = int(c.get("reviews") or 0)
        try:
            rating = float(c.get("rating") or 0)
        except ValueError:
            rating = 0.0
        grade = "B" if reviews >= 100 and rating >= 4.4 else "C"
        if slot == "c":
            seen_txt = "NO Website button"
            angle = "Slot c: the Google listing shows no website button (seen in the Maps results list " + day + ")."
        else:
            seen_txt = "a Website button that opens " + c.get("website_host", "a social page")
            angle = "Slot a-instagram: the Google listing website button opens an Instagram profile (seen " + day + ")."
        key = "detailing-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        entries.append({
            "type": "lead", "key": key, "tags": ["detailing", "daily-" + day, "maps-list"],
            "data": {
                "name": name, "city": c["city"],
                "product": "Booking + proof page, Google profile clean-up and monthly upkeep, WhatsApp booking set-up",
                "campaign": "Car / bike detailing studios: booking + proof page and Google profile upkeep (Gujarat)",
                "campaign_key": "detailing-studios-gujarat-2026-10", "grade": grade, "status": "researched", "contacted": False,
                "researched": day + " (Google Maps list view in the browser)", "language": "EN",
                "language_note": "Template is Hindi; reply in the language the owner uses (Gujarati / Hindi / English).",
                "best_channel": "Template iv_detailing_video_hi_v1, one lead at a time, after the send-day re-check and the owner's OK code.",
                "best_angle": angle,
                "contacts": [{"kind": "phone", "value": phone, "source": "Google Maps results list (read " + day + ")",
                              "note": "The listing's own number; WhatsApp not confirmed; owner vs front desk unknown."}],
                "observed_facts": ["Google Maps list view " + day + ": " + name + ", " + c["city"] + ": " + str(c.get("rating")) +
                                   " stars, " + str(reviews) + " reviews, a phone number, and " + seen_txt + "."],
                "hypotheses": ["Need is inferred, not observed."],
                "case_against": "Only the Maps list card was read: the listing was not opened; chain / multi-outlet status, owner identity and WhatsApp were not checked.",
                "verification": "Maps results list only (not opened); re-check on the send day."}})
        order += 1
        ref = refs[slot]
        new_params.append({
            "order": order, "key": key, "brand_short": short, "city": c["city"].split(" (")[0], "slot_code": slot,
            "slot_meaning": dic[slot]["meaning"], "confidence": "medium", "status": "sendable after the send-day re-check",
            "lead_label": name, "body_params": [short, dic[slot]["hi"]],
            "rendered_body_chars": ref["rendered_body_chars"] - len(ref["body_params"][0]) + len(short), "fallback": None,
            "recheck_on_send_day": "Open the Maps listing '" + name + "' (" + c["city"] + "): the website row must be as recorded (slot " + slot +
                                   ") and the phone the same; otherwise DROP the lead. Also check it is not a multi-outlet chain.",
            "caveats": "Only the Maps list card was read on " + day + "; owner reach and WhatsApp unproven."})
    print("new leads:", len(entries), "| skipped:", skipped)
    for e in entries:
        print("  ", e["data"]["grade"], e["key"])
    if not apply:
        print("dry run: nothing written (add --apply)")
        return 0
    out = CAMP / ("detailing-studios-gujarat.leads_maps_" + day + ".entries.json")
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    cur = json.loads(LOOKUP.read_text(encoding="utf-8"))
    have = {e["key"] for e in cur}
    cur += [e for e in entries if e["key"] not in have]
    LOOKUP.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
    params["leads"].extend(new_params)
    PARAMS.write_text(json.dumps(params, ensure_ascii=False, indent=1), encoding="utf-8")
    with SEEN.open("a", encoding="utf-8") as f:
        f.write("\n" + "\n".join(e["data"]["name"] for e in entries) + "\n")
    print("written:", out)
    print("push:  bash agent/deploy/vps_run.sh agent/deploy/vps_console_push.sh", out.relative_to(REPO).as_posix(), "agent/tools/console.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
