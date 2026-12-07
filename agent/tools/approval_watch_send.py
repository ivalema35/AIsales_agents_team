# -*- coding: utf-8 -*-
"""approval_watch_send.py - wait for the owner's OWN approvals, then run the SAME send command once per approved code.

Why: the owner approves each action by sending "OK <CODE>" from his own WhatsApp (the CRM records it); this loop only saves a round trip.
It cannot approve anything and it cannot send anything the gate would refuse: every command below is the normal send tool with
--live --approval <CODE>, so the hash check, pause flag, suppression list, caps, send window and duplicate guard all still apply.
A code that is rejected / expired / already used is reported and skipped. Nothing is sent without the CRM saying status=approved.

Usage (attended desktop session only):
  python agent/tools/approval_watch_send.py jobs.json [--minutes 120] [--poll 10] [--gap 90]
jobs.json = [{"code": "NRQ8J", "label": "email Brij", "cmd": ["python", "agent/tools/send_email.py", "--to", ..., "--live", "--approval", "NRQ8J"], "group": "email"}, ...]
Jobs with the same non-empty "group" are run one after another with --gap seconds between them (WhatsApp templates: one by one)."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def status_of(code):
    p = subprocess.run([sys.executable, str(REPO / "agent" / "tools" / "crm.py"), "approval", code], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(REPO), timeout=60)
    first = (p.stdout or "").splitlines()[:1]
    line = first[0] if first else ""
    for word in ("approved", "pending", "rejected", "expired", "consumed"):
        if "status=" + word in line:
            return word
    return "unknown"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs")
    ap.add_argument("--minutes", type=int, default=120)
    ap.add_argument("--poll", type=int, default=10)
    ap.add_argument("--gap", type=int, default=90)
    a = ap.parse_args()
    jobs = json.loads(Path(a.jobs).read_text(encoding="utf-8"))
    pending = {j["code"]: j for j in jobs}
    last_run = {}
    deadline = time.time() + a.minutes * 60
    print("watching %d approvals: %s" % (len(pending), ", ".join("%s(%s)" % (j["code"], j["label"]) for j in jobs)), flush=True)
    while pending and time.time() < deadline:
        for code, job in list(pending.items()):
            try:
                st = status_of(code)
            except Exception as exc:  # noqa: BLE001 - a flaky network call must not stop the watcher
                print("  %s: status check failed (%s), will retry" % (code, type(exc).__name__), flush=True)
                continue
            if st == "approved":
                group = job.get("group") or ""
                if group and time.time() - last_run.get(group, 0) < a.gap:
                    continue                                        # one by one: wait for the gap since the last send of this group
                print("[%s] %s APPROVED -> sending" % (time.strftime("%H:%M:%S"), job["label"]), flush=True)
                p = subprocess.run(job["cmd"], capture_output=True, text=True, encoding="utf-8", cwd=str(REPO), timeout=300)
                tail = "\n".join((p.stdout + p.stderr).strip().splitlines()[-6:])
                print("    exit=%d\n%s" % (p.returncode, tail), flush=True)
                if p.returncode == 2 and "outside the send window" in (p.stdout + p.stderr):
                    # the owner's OK is valid and NOT used up (the tool blocks before it spends the code): keep waiting, try again when the window opens
                    print("    -> approved, but outside the send window: will retry", flush=True)
                    continue
                if group:
                    last_run[group] = time.time()
                del pending[code]
            elif st in ("rejected", "expired", "consumed"):
                print("[%s] %s: approval is %s - skipped" % (time.strftime("%H:%M:%S"), job["label"], st), flush=True)
                del pending[code]
        if pending:
            time.sleep(a.poll)
    for code, job in pending.items():
        print("TIMEOUT: %s (%s) was never approved" % (code, job["label"]), flush=True)
    print("watcher finished", flush=True)


if __name__ == "__main__":
    main()
