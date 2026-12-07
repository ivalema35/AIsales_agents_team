#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Agent Console ka chhota client: agent yahan se dashboard me entries (campaign, lead, activity ...) likhta/padhta hai.
Sirf standard library - isliye PC par bhi chalta hai aur VPS par bhi (Python 3.9+). Console server: console/app.py, API = /v1/entries.

  python console.py push FILE      # FILE = JSON: ek entry {"type","key","data","tags"} ya unki list. Same (type,key) dubara bheji to UPDATE hoti hai
                                   # (duplicate nahi banti), isliye re-run safe hai.
  python console.py list TYPE      # us type ki live entries (sirf key + naam) dikhata hai

Settings (environment ya env-file se):
  CONSOLE_URL           default http://127.0.0.1:5010 (server par). PC se: https://sales.ivinfotech.com
  CONSOLE_API_KEY       bearer key. Na ho to CONSOLE_ENV_FILE (default /opt/agent-console/.env) me CONSOLE_API_KEY= line se padhta hai.
Key kabhi print/log nahi hoti.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

URL = (os.environ.get("CONSOLE_URL") or "http://127.0.0.1:5010").rstrip("/")
ENV_FILE = os.environ.get("CONSOLE_ENV_FILE") or "/opt/agent-console/.env"


def api_key():
    key = (os.environ.get("CONSOLE_API_KEY") or "").strip()
    if key:
        return key
    try:
        for line in Path(ENV_FILE).read_text(encoding="utf-8").splitlines():
            if line.startswith("CONSOLE_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def call(method, path, body=None):
    """Ek API call. (status, json) lautata hai. Key sirf header me jaati hai."""
    key = api_key()
    if not key:
        sys.exit("CONSOLE_API_KEY nahi mili (env ya %s me)." % ENV_FILE)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(URL + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError) as e:
        sys.exit("console tak pahunch nahi paya (%s): %s" % (URL, getattr(e, "reason", e)))


def push(path):
    items = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    items = items if isinstance(items, list) else [items]
    bad = 0
    for it in items:
        status, out = call("POST", "/v1/entries", {k: it[k] for k in ("type", "key", "data", "tags") if k in it})
        verb = {201: "created", 200: "updated"}.get(status, "FAILED %s %s" % (status, out.get("detail") or out.get("error") or ""))
        bad += status not in (200, 201)
        print("%-8s %s/%s" % (verb, it.get("type"), it.get("key")))
    return 1 if bad else 0


def list_type(etype):
    status, out = call("GET", "/v1/entries?type=%s&limit=500" % etype)
    if status != 200:
        sys.exit("list failed: %s %s" % (status, out))
    for e in out["items"]:
        print("%-45s %s" % (e.get("key") or "-", (e.get("data") or {}).get("name") or ""))
    print("%d %s" % (len(out["items"]), etype))
    return 0


def main(argv):
    if len(argv) == 3 and argv[1] == "push":
        return push(argv[2])
    if len(argv) == 3 and argv[1] == "list":
        return list_type(argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
