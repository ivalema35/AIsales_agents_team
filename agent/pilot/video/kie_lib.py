"""kie.ai API helper. Key sirf C:/Users/Administrator/kie_api_key.txt se padhi jaati hai, kabhi print/log nahi hoti.
Spend guard: ledger (kie_ledger.json) me shuru ka balance aur har step ke baad balance; CAP se zyada kharch hone par rukta hai.
"""
import json, re, sys, time, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).parent
KEY_FILE = Path("C:/Users/Administrator/kie_api_key.txt")
BASE = "https://api.kie.ai"
LEDGER = HERE / "kie_ledger.json"
CAP = 300          # user ne kaha: sirf ~300 credits kharch karne hain


def _key():
    k = KEY_FILE.read_text(encoding="utf-8").strip().strip('"').strip("'")
    assert k, "key file empty"
    return k


def _scrub(s):
    k = _key()
    return str(s).replace(k, "<key>")


def call(method, path, body=None, timeout=60):
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + _key(), "Content-Type": "application/json", "User-Agent": "iv-kie/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
    try:
        return json.loads(raw)
    except Exception:
        return {"code": -1, "msg": _scrub(raw[:300])}


def credits():
    r = call("GET", "/api/v1/chat/credit")
    return r.get("data") if r.get("code") == 200 else None


def ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}


def mark(note):
    """balance record karo + CAP check"""
    bal = credits()
    L = ledger()
    if "start" not in L:
        L["start"] = bal
        L["log"] = []
    L["log"].append({"note": note, "balance": bal, "t": time.strftime("%H:%M:%S")})
    LEAD = L["start"] - bal if (bal is not None and L["start"] is not None) else None
    L["spent"] = LEAD
    LEDGER.write_text(json.dumps(L, indent=1), encoding="utf-8")
    return bal, LEAD


def guard():
    L = ledger()
    if L.get("spent") is not None and L["spent"] >= CAP:
        sys.exit("CAP reached: spent %s >= %s. Stop." % (L["spent"], CAP))


def create(model, inp, note=""):
    guard()
    r = call("POST", "/api/v1/jobs/createTask", {"model": model, "input": inp})
    if r.get("code") != 200:
        print("create failed:", _scrub(json.dumps(r, ensure_ascii=False))[:400])
        return None
    return r["data"]["taskId"]


def wait(task_id, every=6, max_s=600):
    t0 = time.time()
    while time.time() - t0 < max_s:
        r = call("GET", "/api/v1/jobs/recordInfo?taskId=" + task_id)
        d = r.get("data") or {}
        st = d.get("state")
        if st in ("success", "fail"):
            return d
        time.sleep(every)
    return {"state": "timeout"}


def urls(d):
    try:
        return json.loads(d.get("resultJson") or "{}").get("resultUrls", [])
    except Exception:
        return []


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "iv-kie/1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        Path(dest).write_bytes(r.read())
    return dest
