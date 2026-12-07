# -*- coding: utf-8 -*-
"""email_status.py - what happened to the emails WE sent (Resend's own status), for the follow-up view.

Read-only: it asks Resend (GET /emails/<id>) about every email in agent/state/sends.jsonl and writes agent/state/email_status.json
({"checked_at", "emails": [{"id", "to", "sent_at", "last_event", "subject"}]}). It sends nothing and changes nothing at Resend.
With --push it uploads that file (and agent/engagement/engagement_ignore.json) to the server and runs the engagement sync once,
so the Leads page in the console shows "Email delivered / bounced / opened" next to the WhatsApp and page facts of each lead.
Resend's last_event: sent, delivered, delivery_delayed, bounced, complained, opened, clicked (opened/clicked appear only if open/click
tracking is switched on for the sending domain at Resend; it is OFF by default, so a lead's real reaction usually shows up as a page visit).
The file holds the recipients' addresses: it stays on this PC and on the server (root only); the console only gets summaries.

  python agent/tools/email_status.py              refresh the file and print a masked table
  python agent/tools/email_status.py --push       ... and push it to the server + run the sync once
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

OUT = C.STATE / "email_status.json"


def our_emails():
    """[(provider_id, sent_at, subject)] from the local send log (newest last)."""
    rows = []
    p = C.STATE / "sends.jsonl"
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("channel") == "email" and r.get("provider_id"):
            rows.append((r["provider_id"], r.get("ts"), r.get("subject") or ""))
    return rows


def resend_get(env, email_id):
    base = (env.get("RESEND_API_BASE_URL") or "https://api.resend.com").rstrip("/")
    req = urllib.request.Request(base + "/emails/" + email_id, headers={"Authorization": "Bearer " + env["RESEND_API_KEY"], "User-Agent": "iv-agent-email-status"})
    with C.opener_for(req.full_url).open(req, timeout=20) as r:
        return json.load(r)


def main():
    C.start()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--push", action="store_true", help="upload the file to the server and run the engagement sync once")
    a = ap.parse_args()
    env = C.load_env()
    if not env.get("RESEND_API_KEY"):
        sys.exit("RESEND_API_KEY missing")
    rows, failures = [], 0
    for email_id, ts, subject in our_emails():
        d, last_exc = None, None
        for attempt in range(3):                                   # Resend answers 429 when called quickly; a short pause and one or two retries fix that
            try:
                d = resend_get(env, email_id)
                break
            except Exception as exc:  # noqa: BLE001 - one failed lookup must not hide the others
                last_exc = exc
                time.sleep(1.5 * (attempt + 1))
        if d is None:
            failures += 1
            print("  lookup failed for one email (%s)" % type(last_exc).__name__)
            continue
        time.sleep(0.4)
        sent = C.parse_ts(d.get("created_at")) or C.parse_ts(ts, naive_tz=C.IST)
        to = (d.get("to") or [""])[0] if isinstance(d.get("to"), list) else str(d.get("to") or "")
        rows.append({"id": email_id, "to": to.strip().lower(), "sent_at": sent.strftime("%Y-%m-%dT%H:%M:%SZ") if sent else None,
                     "last_event": str(d.get("last_event") or "").lower(), "subject": subject or d.get("subject") or ""})
    if failures:
        # A file with fewer emails than before would make the server forget sends (cards shrink, totals drop): keep the old file and do not push (review 2026-10-17)
        print("NOT WRITTEN: %d lookup(s) failed, so the old %s stays as it is and nothing is pushed. Run it again in a minute." % (failures, OUT.name))
        sys.exit(3)
    OUT.write_text(json.dumps({"checked_at": C.now_ist().isoformat(timespec="seconds"), "emails": rows}, indent=1), encoding="utf-8", newline="\n")
    print("== email status (%d emails, %d lookups failed) -> %s" % (len(rows), failures, OUT.name))
    for r in rows:
        print("   %-12s %s  %s  %s" % (r["last_event"] or "?", (r["sent_at"] or "?")[:16], C.mask_email(r["to"]), r["subject"][:50]))
    if a.push:
        repo = C.ROOT
        # plain "bash" on Windows can be WSL (cannot resolve the repo paths vps_run.sh checks); Git's bin\bash.exe has no realpath on its PATH, usr\bin\bash.exe does
        git_bash = next((Path(x) for x in (r"C:\Program Files\Git\usr\bin\bash.exe", r"C:\Program Files\Git\bin\bash.exe") if Path(x).exists()), Path("bash"))
        cmd = [str(git_bash), "agent/deploy/vps_run.sh", "agent/deploy/vps_email_status_push.sh",
               "agent/state/email_status.json", "agent/engagement/engagement_ignore.json"]
        sys.exit(subprocess.call(cmd, cwd=str(repo)))


if __name__ == "__main__":
    main()
