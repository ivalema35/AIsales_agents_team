# Server par (vps_run.sh se): console me purani / galat details theek karta hai (22 Oct 2026): 2 purane handoffs "done" (resolution ke saath) + campaign ke milestones ko asli plan par.
# Entries delete nahi hoti (sirf status/fields badalte hain). Dobara chalane par wahi result (idempotent).
python3 - <<'PY'
import json, re, urllib.request
env = open("/opt/agent-console/.env", encoding="utf-8").read()
key = re.search(r"^CONSOLE_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
def call(method, path, body=None):
    req = urllib.request.Request("http://127.0.0.1:5010" + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)
def one(etype, k):
    rows = [r for r in call("GET", "/v1/entries?type=%s&limit=500" % etype)["items"] if r.get("key") == k]
    return rows[0] if len(rows) == 1 else None
done = {
    "review-round-1-leads-2026-10": "Done: the researched leads were reviewed and contacted in waves 1 to 3 (email + the owner's personal WhatsApp video message).",
    "apify-monthly-limit-2026-10": "Done: Apify credit was restored on 22 Oct 2026 (new account token); the Meta Ad Library and page scrapes ran again.",
}
for k, why in done.items():
    row = one("handoff", k)
    if not row:
        print("handoff not found:", k); continue
    call("PATCH", "/v1/entries/%d" % row["id"], {"data": {"status": "done", "resolution": why, "resolved_at": "2026-10-22"}})
    print("handoff closed:", k)
camp = one("campaign", "ai-automation-real-estate-gujarat-2026-10")
if camp:
    ms = [m for m in camp["data"].get("milestones", []) if m.get("label") != "Round 1 review"]
    have = {(m.get("date"), m.get("label")) for m in ms}
    for date, label in (("2026-10-21", "Round 3: 4 more leads researched (Shyamal, Vistara, BLJ, Namasya)"),
                        ("2026-10-22", "Round 3 first touch: email + personal video message from the owner's WhatsApp"),
                        ("2026-10-24", "Re-touch the 9 older leads with the personal video message"),
                        ("2026-10-26", "Checkpoint: personal messages vs templates, what to scale")):
        if (date, label) not in have:
            ms.append({"date": date, "label": label})
    ms.sort(key=lambda m: m.get("date") or "")
    call("PATCH", "/v1/entries/%d" % camp["id"], {"data": {"milestones": ms}})
    print("campaign milestones now:", len(ms))
else:
    print("campaign not found")
PY
