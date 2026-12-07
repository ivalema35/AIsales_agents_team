# -*- coding: utf-8 -*-
"""resend_webhook.py - Resend ko batata hai ki email events (sent / delivered / opened / clicked / bounced / complained) hamare server par bheje:
https://sales.ivinfotech.com/hooks/resend  (console/email_hooks.py us par sign check karke events `email_event` entries me rakhta hai; engagement sync unse
CRM ke journey view me "Email delivered / opened / bounced" asli samay ke saath dikhata hai).

  python agent/tools/resend_webhook.py status      Resend me kaun se webhooks hain (secret kabhi print nahi hota)
  python agent/tools/resend_webhook.py create      webhook banata hai (agar is address ka pehle se nahi hai); signing secret SIRF clipboard me jaata hai
  python agent/tools/resend_webhook.py secret      maujooda webhook ka signing secret dobara clipboard me (agar kho gaya)
  python agent/tools/resend_webhook.py delete      is address ka webhook hata deta hai (band karne ke liye)

Secret ko server tak pahunchane ka tareeka (aap ek baar karte hain; value chat/screen/log me kahin nahi aati):
  powershell -NoProfile -ExecutionPolicy Bypass -File agent\\deploy\\set_vps_secret.ps1 -Name CONSOLE_RESEND_WEBHOOK_SECRET      (hidden prompt me Ctrl+V)
Kuch bhejta nahi hai; sirf Resend ke account me webhook ki setting badalta hai (isliye `create` / `delete` sirf owner ki OK ke baad)."""
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

ENDPOINT = "https://sales.ivinfotech.com/hooks/resend"
EVENTS = ["email.sent", "email.delivered", "email.delivery_delayed", "email.bounced", "email.complained", "email.opened", "email.clicked", "email.failed"]
BASE = "https://api.resend.com"


def api(method, path, body=None):
    key = C.load_env().get("RESEND_API_KEY")
    if not key:
        sys.exit("RESEND_API_KEY missing in agent/.env")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "iv-agent-resend-webhook"})
    try:
        with C.opener_for(req.full_url).open(req, timeout=25) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("message", "")
        except Exception:  # noqa: BLE001
            detail = ""
        return exc.code, {"error": str(detail)[:200]}


def to_clipboard(text):
    """Windows clipboard via clip.exe (value goes in on stdin: never in an argument, never printed)."""
    subprocess.run(["clip.exe"], input=text.encode("ascii"), check=True)           # the secret is plain ASCII (whsec_ + base64)


def listing():
    status, out = api("GET", "/webhooks")
    if status != 200:
        sys.exit("could not list webhooks (HTTP %s: %s)" % (status, out.get("error", "")))
    return [w for w in out.get("data", []) if isinstance(w, dict)]


def mine(items):
    return [w for w in items if str(w.get("endpoint", "")).rstrip("/") == ENDPOINT]


def main():
    C.start()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    items = listing()
    ours = mine(items)
    if cmd == "status":
        print("webhooks at Resend: %d (ours: %d)" % (len(items), len(ours)))
        for w in items:
            print("  %s  %-8s %s  events=%s" % (str(w.get("id", ""))[:8], w.get("status", "?"), w.get("endpoint"), ",".join(w.get("events") or [])[:80]))
        return
    if cmd == "create":
        if ours:
            print("already exists (id %s): nothing created. If the server has no secret yet: python agent/tools/resend_webhook.py secret" % str(ours[0].get("id"))[:8])
            return
        status, out = api("POST", "/webhooks", {"endpoint": ENDPOINT, "events": EVENTS})
        if status not in (200, 201) or not out.get("signing_secret"):
            sys.exit("create failed (HTTP %s: %s)" % (status, out.get("error", "")))
        to_clipboard(out["signing_secret"])
        print("webhook created (id %s) for %s" % (str(out.get("id"))[:8], ENDPOINT))
        print("The signing secret is in your CLIPBOARD (it was not printed anywhere). Now run, and paste with Ctrl+V when asked:")
        print(r"  powershell -NoProfile -ExecutionPolicy Bypass -File agent\deploy\set_vps_secret.ps1 -Name CONSOLE_RESEND_WEBHOOK_SECRET")
        return
    if cmd == "secret":
        if not ours:
            sys.exit("no webhook for %s yet: run `create` first" % ENDPOINT)
        status, out = api("GET", "/webhooks/%s" % ours[0]["id"])
        if status != 200 or not out.get("signing_secret"):
            sys.exit("could not read the signing secret (HTTP %s): open the webhook in the Resend dashboard and copy it from there" % status)
        to_clipboard(out["signing_secret"])
        print("The signing secret is in your CLIPBOARD (not printed).")
        return
    if cmd == "delete":
        for w in ours:
            status, _ = api("DELETE", "/webhooks/%s" % w["id"])
            print("deleted %s (HTTP %s)" % (str(w["id"])[:8], status))
        if not ours:
            print("nothing to delete")
        return
    sys.exit("usage: resend_webhook.py status | create | secret | delete")


if __name__ == "__main__":
    main()
