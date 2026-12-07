# -*- coding: utf-8 -*-
"""make_lead_entries.py - lead research workflow ka result (qualified leads JSON) -> Agent Console `lead` entries ki file.
Kuch bhejta/push nahi karta, sirf file banata hai. Push: bash agent/deploy/vps_run.sh agent/deploy/vps_console_push.sh <file> agent/tools/console.py

  python agent/tools/make_lead_entries.py --raw agent/state/campaigns/_research_raw_r2.json --overrides agent/state/campaigns/r2_overrides.json \
      --campaign-key ai-automation-real-estate-gujarat-2026-10 --campaign "AI automation - Gujarat real estate" --round round-2 --date 2026-10-19 \
      --out agent/state/campaigns/ai-automation-real-estate-gujarat-r2.leads.entries.json

Overrides = list of {"match": <business ka ek hissa>, "name", "slug", "summary", "why_hungry"[3], "next_step", "language" ('en'|'gu'|'hi'|''), "tags"[]} - har lead ke liye ek.
Console sirf en/gu/hi language chip samajhta hai: 'mixed' wale ke liye language khali rakho aur language_note me likho.
Output *.leads.entries.json naam ki file me jaati hai: build_email_drafts.py aur campaign_send.py usi se lead ke contacts padhte hain.
Boss ka personal number kabhi entry me nahi jaata (yahan block)."""
import argparse
import json
import re
import sys
from pathlib import Path

BLOCKED = ("<BOSS_NUMBER>",)
KINDS = {"email", "phone", "whatsapp", "website", "facebook", "instagram"}
PROOF = ("Public evidence only (checked %s). Nobody was contacted and reply speed was not measured, so this is a likelihood, not proof. "
         "The real test is the reply to a soft first message.")


def clean_contacts(raw):
    out = []
    for c in raw or []:
        kind = str(c.get("kind", "")).strip().lower()
        value = str(c.get("value", "")).strip()
        if kind not in KINDS or not value:
            continue
        if any(b in re.sub(r"\D", "", value) for b in BLOCKED):
            sys.exit("a blocked (boss personal) number is in the contacts of a lead: refusing")
        out.append({"kind": kind, "value": value, "source": str(c.get("source_url") or c.get("source") or "").strip(), "note": str(c.get("note", "")).strip()})
    return out


def build_entry(lead, ovr, args):
    grade = str(lead.get("grade", "")).upper()
    tier = str(lead.get("hunger_tier", "")).lower()
    d = {
        "name": ovr["name"],
        "legal_name": lead.get("business", ""),
        "city": lead.get("city", ""),
        "product": "AI automation",
        "campaign": args.campaign,
        "campaign_key": args.campaign_key,
        "grade": grade,
        "status": "researched",
        "contacted": False,
        "decision_maker": lead.get("decision_maker", ""),
        "size_cues": lead.get("size_cues", ""),
        "observed_facts": lead.get("observed_facts", []),
        "hypotheses": lead.get("hypotheses", []),
        "case_for": lead.get("case_for", ""),
        "case_against": lead.get("case_against", ""),
        "ability_to_pay": lead.get("ability_to_pay", ""),
        "resistance": lead.get("resistance", ""),
        "best_angle": lead.get("best_angle", ""),
        "best_channel": lead.get("best_channel", ""),
        "contacts": clean_contacts(lead.get("contacts")),
        "researched": args.date,
        "note": "All facts come from public sources dated within 90 days. The need is inferred from their own ads and funnel, not observed as slow replies. Nobody has been contacted.",
        "hunger_score": lead.get("hunger_score"),
        "hunger_tier": tier,
        "hunger_reasons": lead.get("hunger_reasons", []),
        "hunger_gaps": lead.get("gaps", []),
        "proof_level": PROOF % args.date,
        "summary": ovr["summary"],
        "why_hungry": ovr["why_hungry"],
        "next_step": ovr["next_step"],
        "history": [{"date": args.date, "text": "Found during round 2 of the lead research for this campaign"},
                    {"date": args.date, "text": "Public evidence checked and graded %s; hunger %s/10" % (grade, lead.get("hunger_score"))}],
        "language": ovr.get("language", ""),
        "language_note": lead.get("language_note", ""),
    }
    if lead.get("website"):
        d["website"] = lead["website"]
    tags = [args.round, "real-estate", "grade-" + grade.lower(), "tier-" + tier] + list(ovr.get("tags", []))
    return {"type": "lead", "key": "re-gj-" + ovr["slug"], "tags": tags, "data": d}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--overrides", required=True)
    ap.add_argument("--campaign-key", required=True)
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--round", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw = json.loads(Path(a.raw).read_text(encoding="utf-8"))
    ovrs = json.loads(Path(a.overrides).read_text(encoding="utf-8"))
    entries, used = [], set()
    for lead in raw["leads"]:
        hits = [o for o in ovrs if o["match"].lower() in lead.get("business", "").lower()]
        if len(hits) != 1:
            sys.exit("lead %r matches %d overrides (need exactly 1)" % (lead.get("business", "")[:50], len(hits)))
        used.add(hits[0]["match"])
        need = {"name", "slug", "summary", "why_hungry", "next_step"} - set(hits[0])
        if need:
            sys.exit("override %r misses %s" % (hits[0]["match"], sorted(need)))
        entries.append(build_entry(lead, hits[0], a))
    unused = [o["match"] for o in ovrs if o["match"] not in used]
    if unused:
        sys.exit("overrides that matched no lead: %s" % unused)
    keys = [e["key"] for e in entries]
    assert len(keys) == len(set(keys)), "duplicate keys"
    counts = {}
    for e in entries:
        counts[e["data"]["grade"]] = counts.get(e["data"]["grade"], 0) + 1
    entries.append({"type": "activity", "key": "research-done-%s-%s" % (a.campaign_key, a.round), "data": {
        "kind": "research_done",
        "text": "Round 2 lead research done: %d new leads (%s). Free sources only (GujRERA, Meta Ad Library, web). Nobody contacted." % (
            len(entries), ", ".join("%d %s" % (n, g) for g, n in sorted(counts.items()))),
        "campaign": a.campaign}})
    Path(a.out).write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("wrote %s: %d leads + 1 activity (grades %s)" % (a.out, len(entries) - 1, counts))


if __name__ == "__main__":
    main()
