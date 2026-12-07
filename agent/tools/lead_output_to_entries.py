# -*- coding: utf-8 -*-
"""lead_output_to_entries.py - turns the output of the lead-researcher workflow into a console entries file (agent/state/<name>.entries.json).

Only leads with ready_for_campaign = true are written (their `console_entry` was built by the workflow from sourced facts). Nothing is pushed: the owner reviews the file,
then pushes it with  bash agent/deploy/vps_run.sh agent/deploy/vps_console_push.sh agent/state/<name>.entries.json agent/tools/console.py
  python agent/tools/lead_output_to_entries.py <researcher_output.json> <name> [--include-c]
The input can be the bare researcher result or a wrapper that holds it under "research" / "result" (the eval harness output)."""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def find_leads(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get("leads"), list) and obj["leads"] and isinstance(obj["leads"][0], dict) and "final_grade" in obj["leads"][0]:
            return obj["leads"]
        for v in obj.values():
            hit = find_leads(v)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = find_leads(v)
            if hit:
                return hit
    return []


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    src, name = Path(argv[1]), argv[2]
    include_c = "--include-c" in argv
    if not re.fullmatch(r"[a-z0-9_-]{3,40}", name):
        sys.exit("name must be lowercase letters, digits, - or _")
    leads = find_leads(json.loads(src.read_text(encoding="utf-8")))
    entries, skipped = [], []
    for lead in leads:
        entry = lead.get("console_entry")
        if entry and lead.get("ready_for_campaign"):
            entries.append(entry)
        elif include_c and lead.get("final_grade") == "C" and lead.get("dossier"):
            skipped.append((lead.get("business"), "grade C: not written (needs a manual entry)"))
        else:
            skipped.append((lead.get("business"), lead.get("reason_not_ready") or lead.get("final_grade")))
    out = REPO / "agent" / "state" / ("%s.entries.json" % name)
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("wrote %d entr%s to %s" % (len(entries), "y" if len(entries) == 1 else "ies", out))
    for b, why in skipped:
        print("  not written: %s -> %s" % (b, str(why)[:100]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
