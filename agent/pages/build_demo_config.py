# -*- coding: utf-8 -*-
"""leads.json se WhatsApp demo responder ki project list banata hai: backend/services/demo_projects.json
(key = project ka naam sirf letters+digits me, jaise 'prideaura'). Responder lead ke likhe shabd kabhi wapas nahi bhejta:
text me 'send the demo for <Project>' aaye to wo sirf is list ki key hai, aur jawab me HAMARA likha naam jaata hai.
  python agent/pages/build_demo_config.py
Button ke naam WhatsApp me 20 characters se zyada nahi ho sakte: yahan check hota hai."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "backend" / "services" / "demo_projects.json"
DEFAULT_BUDGET = ["Up to 75 lakh", "75 lakh to 1.5 cr", "Above 1.5 crore"]       # sample bands (the demo says "sample"), editable per lead via "budget"


def main():
    cfg = json.loads((HERE / "leads.json").read_text(encoding="utf-8"))
    out = {}
    for lead in cfg["leads"]:
        key = re.sub(r"[^a-z0-9]", "", lead["project"].lower())
        budget = lead.get("budget") or DEFAULT_BUDGET
        types = [lead["bhk1"], lead["bhk2"]]
        for label in budget + types + ["Not sure yet"]:
            if len(label) > 20:
                sys.exit("button label too long (%d > 20): %r for %s" % (len(label), label, lead["project"]))
        if len(budget) != 3:
            sys.exit("budget needs exactly 3 options for " + lead["project"])
        out[key] = {"name": lead["project"], "brand": lead["brand"], "types": types, "budget": budget, "slug": lead["slug"]}
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    print("wrote %s (%d projects: %s)" % (OUT, len(out), ", ".join(out)))


if __name__ == "__main__":
    main()
