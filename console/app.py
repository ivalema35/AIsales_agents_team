# -*- coding: utf-8 -*-
"""Agent Console - the owner's read-only dashboard for the agentic sales system (replaces the old CRM screens).

The owner logs in and LOOKS (his one write: the "Add lead" form at /leads/new). The agent writes: everything on screen comes from generic "entries" (type + JSON data + tags) that the agent
creates through an authenticated HTTPS API, so the agent decides what to track and no field is hard-coded here.
  entry types the screens understand (all fields optional; unknown types / fields are simply stored):
    product   key=slug   data: name, tagline, description, buyers[]
    campaign  key=slug   data: name, product, segment, status (draft|active|paused|done), leads, sent, replies, budget_used, budget_cap, unit
    lead      data: name, city, product, campaign (+campaign_key), grade (A|B|C|reject), status, contacted, best_angle, best_channel, case_for, case_against,
              observed_facts[], hypotheses[], contacts[{kind,value,source,note}], ...  (see leads_view.prepare; every field optional)
    activity  data: text, kind (sent|reply|lead_found|...), campaign
    metric    key=apify_spend|kie_credits|claude_usage  data: label, used, cap, unit      approval / handoff  data: title, status (open|pending|done)
    heartbeat key=agent  data: state, text      (its updated_at tells whether the agent is alive)
No hard delete (business data): DELETE only sets deleted_at. Every write is recorded in the audit table.
PUBLIC exception (no login): /p/<slug> serves the unlisted lead landing pages that the agent builds (agent/pages/build_pages.py) from the pages folder,
noindex, own CSP, and counts non-bot opens in `pageviews` (read by the agent at GET /v1/pageviews, shown on the Leads page).

Run locally:  CONSOLE_PASSWORD=... CONSOLE_API_KEY=... python console/app.py      Production: gunicorn (see deploy/deploy_console.sh)
"""
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, abort, g, jsonify, redirect, render_template, request, send_from_directory, session, url_for

BASE = Path(__file__).resolve().parent
import sys  # noqa: E402
sys.path.insert(0, str(BASE))
import calendar_view as cv  # noqa: E402
import email_hooks  # noqa: E402
import leads_view as lv  # noqa: E402
import lead_calendar as lcal  # noqa: E402
import lead_form as lf  # noqa: E402
import msg_view as mv  # noqa: E402

# The owner works in India: "today" on the calendar and in the greeting is IST unless CONSOLE_TZ_OFFSET_MIN says otherwise.
LOCAL_TZ = timezone(timedelta(minutes=int(os.environ.get("CONSOLE_TZ_OFFSET_MIN", "330"))))
TYPE_RE = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
# Overview ka date filter: Today (default) | 7 days | This month | All data | Date range (?range=custom&from=YYYY-MM-DD&to=YYYY-MM-DD). "30d" purane bookmarks ke liye chalta rehta hai.
PERIODS = ("today", "7d", "month", "all", "custom")
ENGAGED_KINDS = {"page_opened", "video_played", "cta_clicked"}
EMAIL_KINDS = {"email_sent"}
STATUSES = ("active", "paused", "draft", "done")
SENT_KINDS = {"sent", "email_sent", "wa_sent", "whatsapp_sent", "template_sent"}
REPLY_KINDS = {"reply", "reply_received", "lead_reply"}
# Login ke baad sirf in pages par bheja jaata hai: "next" ko kabhi bhi aise hi redirect nahi karte (open redirect se phishing ho sakti hai)
ALLOWED_NEXT = {"/", "/leads", "/leads/new", "/products", "/campaigns"}
# Agent ki likhi entry par limit: gehri nesting ya lakhon chhote items se page load par memory/CPU na phoole (64 KB size limit akeli kaafi nahi)
MAX_DEPTH, MAX_NODES, MAX_LIST = 6, 3000, 300
LEADS_LIMIT = 2000


def load_dotenv(path):
    """KEY=VALUE lines -> os.environ (only keys that are not set yet). Used for local runs; systemd passes the real environment."""
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_ts(value):
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def backdated(value):
    """Optional created_at sent by the agent when it creates an entry (a fact that happened earlier than the sync that noticed it, e.g. yesterday's email):
    an ISO time that is not in the future (5 minutes of clock slack) and not older than 120 days; anything else is ignored (the entry gets 'now')."""
    d = parse_ts(value) if value else None
    if d is None:
        return None
    now = datetime.now(timezone.utc)
    if d > now + timedelta(minutes=5) or d < now - timedelta(days=120):
        return None
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


def resolve_period(args, now=None):
    """Overview ke date filter ko ek period me badalta hai. Din ki seema hamesha apne timezone (IST) ke midnight par hai, UTC par nahi.
    Returns key, label (screen par dikhne wala), since / until (UTC datetime ya None = bandhan nahi), from_value / to_value (date form ke liye), bad (custom dates galat thi)."""
    now = now or datetime.now(timezone.utc)
    day0 = now.astimezone(LOCAL_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    key = args.get("range") or "today"
    if key not in PERIODS and key != "30d":
        key = "today"
    since = until = None
    bad = False
    from_d, to_d = (day0 - timedelta(days=6)).date(), day0.date()          # custom form ke default: pichhle 7 din
    if key == "today":
        since, label = day0, "today"
    elif key == "7d":
        since, label = day0 - timedelta(days=6), "the last 7 days"
    elif key == "30d":
        since, label = day0 - timedelta(days=29), "the last 30 days"
    elif key == "month":
        since, label = day0.replace(day=1), "this month"
    elif key == "all":
        label = "all time"
    else:
        try:
            a, b = date.fromisoformat(args.get("from", "")), date.fromisoformat(args.get("to", ""))
            if not (2000 <= a.year <= 2100 and 2000 <= b.year <= 2100):
                raise ValueError("year out of range")
        except (TypeError, ValueError):
            a, b, bad = from_d, to_d, True
        if b < a:                                                           # ulte dates: chupchap seedha kar do
            a, b = b, a
        from_d, to_d = a, b
        since = datetime.combine(a, datetime.min.time(), tzinfo=LOCAL_TZ)
        until = datetime.combine(b + timedelta(days=1), datetime.min.time(), tzinfo=LOCAL_TZ)      # "to" wala poora din shamil (agle din ke midnight tak)

        def show(d):
            return "%d %s%s" % (d.day, d.strftime("%b"), "" if d.year == day0.year else " %d" % d.year)
        label = show(a) if a == b else "%s to %s" % (show(a), show(b))
    return {"key": key, "label": label, "since": since.astimezone(timezone.utc) if since else None, "until": until.astimezone(timezone.utc) if until else None,
            "from_value": from_d.isoformat(), "to_value": to_d.isoformat(), "bad": bad}


def who(activity):
    """Ek lead ko ek hi baar ginne ke liye: activity ki `lead` field, warna text ka "Naam: ..." wala hissa, warna activity ka apna id."""
    d = activity["data"]
    name = str(d.get("lead") or str(d.get("text") or "").split(":")[0]).strip().lower()
    return name or "#%s" % activity["id"]


def kpi_cards(found, scope_acts, total_leads, where):
    """Overview ke 4 KPI cards (Leads found, Outreached, Replies, Engaged) ek scope ke liye: scope = chuna hua period ya calendar ka ek din.
    found = us scope me mili leads (calendar jaisi ginti), scope_acts = us scope ki activities, where = sub-line ke liye "in this period" / "on this day".
    Page ke server-render aur calendar ke har din (JSON) dono yahi function use karte hain, isliye kisi din ke numbers aur wahi period hamesha barabar aate hain."""
    sent = [a for a in scope_acts if a["data"].get("kind") in SENT_KINDS]
    emails = sum(1 for a in sent if a["data"].get("kind") in EMAIL_KINDS)
    replies = sum(1 for a in scope_acts if a["data"].get("kind") in REPLY_KINDS)
    engaged = {who(a) for a in scope_acts if a["data"].get("kind") in ENGAGED_KINDS}
    if sent:
        sent_sub = "%d message%s: %d email, %d WhatsApp" % (len(sent), "" if len(sent) == 1 else "s", emails, len(sent) - emails)
    else:
        sent_sub = "nothing sent " + where
    return [
        {"label": "Leads found", "value": found, "sub": "%d in total" % total_leads if total_leads else "none yet", "icon": "users"},
        {"label": "Outreached", "value": len({who(a) for a in sent}), "sub": sent_sub, "icon": "send"},
        {"label": "Replies", "value": replies, "sub": ("%d%% reply rate" % round(replies / len(sent) * 100)) if sent else "no sends " + where, "icon": "reply"},
        {"label": "Engaged", "value": len(engaged), "sub": "opened the page or played the video", "icon": "activity"},
    ]


def relative_time(value):
    d = parse_ts(value)
    if not d:
        return ""
    s = (datetime.now(timezone.utc) - d).total_seconds()
    if s < 45:
        return "just now"
    if s < 3600:
        return "%d min ago" % max(1, s // 60)
    if s < 86400:
        return "%d h ago" % (s // 3600)
    if s < 86400 * 2:
        return "yesterday"
    return "%d days ago" % (s // 86400)


SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
  id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT NOT NULL, key TEXT, data TEXT NOT NULL DEFAULT '{}', tags TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, deleted_at TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS ux_entries_type_key ON entries(type, key) WHERE key IS NOT NULL AND deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_entries_type ON entries(type, updated_at);
CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, entry_id INTEGER, detail TEXT);
CREATE TABLE IF NOT EXISTS pageviews (id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL, ts TEXT NOT NULL, device TEXT);
CREATE INDEX IF NOT EXISTS ix_pageviews_slug ON pageviews(slug, ts);
"""


def create_app(overrides=None):
    load_dotenv(BASE / ".env")
    app = Flask(__name__)
    data_dir = Path(os.environ.get("CONSOLE_DATA_DIR") or BASE / "data")
    data_dir.mkdir(parents=True, exist_ok=True)
    secret_file = data_dir / "secret_key"
    if not os.environ.get("CONSOLE_SECRET_KEY"):
        if not secret_file.exists():
            secret_file.write_text(secrets.token_hex(32), encoding="utf-8")
            try:
                os.chmod(secret_file, 0o600)
            except OSError:
                pass
        os.environ["CONSOLE_SECRET_KEY"] = secret_file.read_text(encoding="utf-8").strip()
    app.config.update(
        SECRET_KEY=os.environ["CONSOLE_SECRET_KEY"], DB_PATH=str(data_dir / "console.db"), PAGES_DIR=str(os.environ.get("CONSOLE_PAGES_DIR") or data_dir / "pages"),
        PAGES_ON=os.environ.get("CONSOLE_PAGES_ENABLED") == "1",                 # the public /p/<slug> pages are OFF unless explicitly enabled (the live landing pages are on ivinfotech.com)
        PASSWORD=os.environ.get("CONSOLE_PASSWORD", ""), API_KEY=os.environ.get("CONSOLE_API_KEY", ""),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("CONSOLE_INSECURE_COOKIES") != "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12), MAX_CONTENT_LENGTH=256 * 1024)
    app.config.update(overrides or {})
    app.jinja_env.filters["ago"] = relative_time
    app.failed_logins = {}

    # ------------------------------------------------------------------ database
    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"], timeout=10)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA journal_mode=WAL")
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    def init_db():
        conn = sqlite3.connect(app.config["DB_PATH"])
        conn.executescript(SCHEMA)
        # Products from seed/products.json (ivinfotech.com services). Safe to run on every start and on every update, and it never makes a duplicate:
        #   - a product is added only if its key AND its name are both unknown (a product the agent already added under another key counts);
        #   - one the database already has gets only its MISSING fields filled in (the website link ...): nothing the agent or the owner wrote is overwritten;
        #   - one that was deleted (soft delete) stays deleted.
        seed = BASE / "seed" / "products.json"
        if seed.exists():
            ts = now_iso()
            live_names = {str(json.loads(r[0] or "{}").get("name", "")).strip().lower()
                          for r in conn.execute("SELECT data FROM entries WHERE type='product' AND deleted_at IS NULL")}
            for p in json.loads(seed.read_text(encoding="utf-8")):
                have = conn.execute("SELECT id, data, deleted_at FROM entries WHERE type='product' AND key=? ORDER BY id DESC LIMIT 1", (p["key"],)).fetchone()
                if have is None:
                    if str(p["data"].get("name", "")).strip().lower() in live_names:
                        continue
                    conn.execute("INSERT INTO entries(type,key,data,tags,created_at,updated_at) VALUES('product',?,?,?,?,?)",
                                 (p["key"], json.dumps(p["data"], ensure_ascii=False), "[]", ts, ts))
                elif have[2] is None:
                    current = json.loads(have[1] or "{}")
                    missing = {k: v for k, v in p["data"].items() if k not in current}
                    if missing:
                        conn.execute("UPDATE entries SET data=? WHERE id=?", (json.dumps({**current, **missing}, ensure_ascii=False), have[0]))
        conn.commit()
        conn.close()

    init_db()

    def row(r):
        return {"id": r["id"], "type": r["type"], "key": r["key"], "data": json.loads(r["data"] or "{}"), "tags": json.loads(r["tags"] or "[]"),
                "created_at": r["created_at"], "updated_at": r["updated_at"]}

    def entries(etype, limit=500):
        rs = db().execute("SELECT * FROM entries WHERE type=? AND deleted_at IS NULL ORDER BY updated_at DESC, id DESC LIMIT ?", (etype, limit)).fetchall()
        return [row(r) for r in rs]

    def engagement_by_slug():
        """slug -> engagement entry (agent har messaged lead ke liye ek likhta hai, key = page slug). Leads aur Overview dono isi se padhte hain."""
        return {e["key"]: e for e in entries("engagement", LEADS_LIMIT) if e.get("key")}

    def lead_world():
        """Sab leads, har ek ke saath campaign, engagement, activity, bheje gaye msg aur "kya hua" ke facts. Leads aur Campaign pages dono isi se."""
        camps = entries("campaign")
        alias = {}
        for c in camps:
            if c["key"]:
                alias[c["key"].lower()] = c["key"]
                alias.setdefault(str(c["data"].get("name") or c["key"]).lower(), c["key"])
        eng = engagement_by_slug()
        acts = mv.by_lead(entries("activity", 5000))
        msgs = mv.by_lead(entries("message", 5000))
        today = datetime.now(LOCAL_TZ).date()
        out = []
        for e in entries("lead", LEADS_LIMIT):
            light = lv.prepare_light(e)
            light["camp"] = next((alias[v.lower()] for v in (light["campaign_key"], light["campaign"]) if v and v.lower() in alias), light["campaign_key"] or light["campaign"])
            eng_entry = eng.get(light["slug"]) if light["slug"] else None
            name = str(e["data"].get("name") or "")
            mine = mv.of_lead(acts, e["key"], name)
            sent_msgs = mv.of_lead(msgs, e["key"], name)
            facts = mv.facts(e["data"], eng_entry["data"] if eng_entry else None, mine, sent_msgs)
            out.append({"entry": e, "light": light, "eng": eng_entry, "acts": mine, "messages": sent_msgs, "facts": facts,
                        "found": lcal.found_day(e, LOCAL_TZ, today)})
        return camps, alias, out

    def audit(actor, action, entry_id=None, detail=""):
        db().execute("INSERT INTO audit(ts,actor,action,entry_id,detail) VALUES(?,?,?,?,?)", (now_iso(), actor, action, entry_id, str(detail)[:300]))

    # ------------------------------------------------------------------ security headers
    @app.after_request
    def headers(resp):
        public = request.path.startswith("/p/")
        resp.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; font-src 'self'; "
                                                   + ("media-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" if public else
                                                      "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"))
        if public:                                   # an unlisted page for one lead: never indexed, small cache for the heavy files (video, fonts)
            resp.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
            resp.headers["Referrer-Policy"] = "no-referrer"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            resp.headers["Cache-Control"] = "no-cache" if request.path.count("/") == 2 else "public, max-age=3600"
            return resp
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Cache-Control"] = "no-store" if request.path != "/static" and not request.path.startswith("/static/") else resp.headers.get("Cache-Control", "")
        return resp

    # ------------------------------------------------------------------ public lead pages (no login, unlisted, noindex)
    slug_re = re.compile(r"^[a-z0-9][a-z0-9-]{5,60}$")
    asset_re = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}(/[A-Za-z0-9][A-Za-z0-9._-]{0,79})?$")      # one file, or one file inside one sub-folder (fonts/)
    bot_re = re.compile(r"bot|crawl|spider|preview|facebookexternalhit|whatsapp|slurp|curl|python|monitor|headless", re.I)

    def page_dir(slug):
        if not app.config.get("PAGES_ON"):
            return None
        d = Path(app.config["PAGES_DIR"]) / slug
        return d if slug_re.match(slug) and d.is_dir() else None

    @app.get("/p/<slug>")
    def public_page(slug):
        d = page_dir(slug)
        if not d or not (d / "index.html").is_file():
            abort(404)
        ua = request.headers.get("User-Agent", "")
        device = "bot" if bot_re.search(ua) else ("mobile" if "Mobi" in ua else "desktop")
        db().execute("INSERT INTO pageviews(slug, ts, device) VALUES(?,?,?)", (slug, now_iso(), device))
        db().commit()
        return send_from_directory(d, "index.html", mimetype="text/html")

    @app.get("/p/<slug>/<path:name>")
    def public_page_file(slug, name):
        d = page_dir(slug)
        if not d or not asset_re.match(name) or ".." in name.split("/"):
            abort(404)
        return send_from_directory(d, name, conditional=True)          # conditional = Range requests, so the video can start and seek on phones

    def page_views():
        """slug -> {views (people, bots excluded), last (ISO time), mobile (how many on a phone)}"""
        rows = db().execute("SELECT slug, COUNT(*) n, MAX(ts) last, SUM(device='mobile') mob FROM pageviews WHERE device != 'bot' GROUP BY slug").fetchall()
        return {r["slug"]: {"views": r["n"], "last": r["last"], "mobile": r["mob"] or 0} for r in rows}

    # ------------------------------------------------------------------ owner login (read-only dashboard)
    def client_ip():
        fwd = request.headers.get("X-Forwarded-For", "")
        return (fwd.split(",")[-1].strip() if fwd else "") or request.remote_addr or "?"   # last hop = the one our own proxy added

    def login_required(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if not session.get("owner"):
                return redirect(url_for("login", next=request.path))
            return fn(*a, **kw)
        return wrapper

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            session["csrf"] = secrets.token_urlsafe(24)
            return render_template("login.html", error=None, csrf=session["csrf"], enabled=bool(app.config["PASSWORD"]))
        ip, t = client_ip(), time.time()
        recent = [x for x in app.failed_logins.get(ip, []) if t - x < 600]
        app.failed_logins[ip] = recent
        if len(recent) >= 5:
            return render_template("login.html", error="Too many attempts. Try again in a few minutes.", csrf=session.get("csrf", ""), enabled=True), 429
        ok = (app.config["PASSWORD"] and hmac.compare_digest(request.form.get("password", "").encode(), app.config["PASSWORD"].encode())
              and hmac.compare_digest(str(request.form.get("csrf", "")).encode(), str(session.get("csrf", "")).encode()))
        if not ok:
            recent.append(t)
            session["csrf"] = secrets.token_urlsafe(24)
            return render_template("login.html", error="Wrong password.", csrf=session["csrf"], enabled=bool(app.config["PASSWORD"])), 401
        session.clear()
        session["owner"] = True
        session.permanent = True
        nxt = request.args.get("next", "/")
        return redirect(nxt if nxt in ALLOWED_NEXT else "/")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # ------------------------------------------------------------------ shared page data
    def shell():
        beat = next(iter(entries("heartbeat", 1)), None)
        age = (datetime.now(timezone.utc) - parse_ts(beat["updated_at"])).total_seconds() if beat and parse_ts(beat["updated_at"]) else None
        state = "waiting" if beat is None else ("online" if age is not None and age < 600 else "idle")
        label = {"waiting": "Waiting for the agent", "online": "Agent online", "idle": "Agent idle"}[state]
        meters = [m for m in entries("metric", 20) if m["key"] in ("kie_credits", "apify_spend", "claude_usage")]
        return {"agent_state": state, "agent_label": label, "agent_seen": relative_time(beat["updated_at"]) if beat else "", "meters": meters}

    def pct(used, cap):
        try:                              # the agent decides which fields exist: a missing one reaches us as a Jinja "Undefined"
            return max(0, min(100, round(float(used) / float(cap) * 100)))
        except Exception:                 # noqa: BLE001 - TypeError, ValueError, ZeroDivisionError, jinja2.UndefinedError ...
            return None

    app.jinja_env.globals["pct"] = pct

    def sparkline(acts, today, days=14, width=200, height=48, pad=4):
        """Activity per day for the last `days` days as SVG point lists (a line and a filled area). Pure numbers, no inline style needed."""
        counts = {(today - timedelta(days=i)).isoformat(): 0 for i in range(days)}
        for a in acts:
            d = parse_ts(a["created_at"])
            if d:
                key = d.astimezone(LOCAL_TZ).date().isoformat()
                if key in counts:
                    counts[key] += 1
        series = [counts[(today - timedelta(days=days - 1 - i)).isoformat()] for i in range(days)]
        top = max(series) or 1
        pts = [(round(i * width / (days - 1), 1), round(height - pad - (v / top) * (height - 2 * pad), 1)) for i, v in enumerate(series)]
        line = " ".join("%s,%s" % p for p in pts)
        return {"line": line, "area": "0,%d %s %d,%d" % (height, line, width, height), "total": sum(series), "peak": max(series), "days": days,
                "last": pts[-1]}

    def pipeline_tile(lead_entries):
        """Overview ka "Pipeline" tile: har lead sirf ek stage me (jahan abhi hai). Ginti leads_view.pipeline_stage se aati hai - wahi function /leads?stage= ka filter bhi use karta hai,
        isliye tile ka number aur click ke baad ki list hamesha barabar hoti hai."""
        eng = engagement_by_slug()
        counts = lv.pipeline_counts([(e["data"], (eng.get(lv.slug_of(e["data"])) or {}).get("data")) for e in lead_entries])
        total = sum(counts[key] for key, _label, _sub in lv.PIPELINE)
        stages = []
        for number, (key, label, sub) in enumerate(lv.PIPELINE, start=1):
            n = counts[key]
            # bar = poori leads me se kitna hissa (chhota non-zero bhi thoda dikhe, isliye minimum 3)
            stages.append({"no": number, "key": key, "label": label, "sub": sub, "count": n, "pct": max(3, round(n / total * 100)) if n and total else 0,
                           "href": url_for("leads", stage=key) if n else ""})
        return {"stages": stages, "total": total, "closed": counts["closed"], "closed_href": url_for("leads", stage="closed") if counts["closed"] else ""}

    # ------------------------------------------------------------------ pages
    @app.get("/")
    @login_required
    def overview():
        period = resolve_period(request.args)
        rng = period["key"]

        def inside_dt(d):
            return (period["since"] is None or d >= period["since"]) and (period["until"] is None or d < period["until"])

        def inside(value):
            d = parse_ts(value)
            return True if d is None else inside_dt(d)

        campaigns, leads = entries("campaign"), entries("lead")
        # newest FACTS first: agent facts are written later than they happened (backdated created_at), so the feed is ordered by when they happened, not by when they were stored
        acts = sorted(entries("activity", LEADS_LIMIT), key=lambda a: (a["created_at"], a["id"]), reverse=True)
        active = sum(1 for c in campaigns if c["data"].get("status") == "active")
        today = datetime.now(LOCAL_TZ).date()
        # Leads calendar: har din kitni leads mili (rang) + us din ki leads (right panel). Page ko ek JSON milta hai, baaki browser me.
        lead_cal = lcal.build(leads, today, LOCAL_TZ, lambda eid: url_for("leads", lead=eid) if eid else "")

        # KPI cards = chuna hua scope: period (Today / 7 days / ...) ya calendar ka ek din. "Leads found" calendar ki hi ginti se aati hai (researched din), taaki
        # calendar ke kisi din ka number aur KPI hamesha barabar rahe. Poora total sirf "Leads found" ki sub-line me: "26 in total".
        found = sum(info["n"] for iso, info in lead_cal["days"].items() if inside_dt(datetime.combine(date.fromisoformat(iso), datetime.min.time(), tzinfo=LOCAL_TZ)))
        kpis = kpi_cards(found, [a for a in acts if inside(a["created_at"])], len(leads), "in this period")
        kpis[0]["href"] = url_for("leads") if leads else ""

        # Calendar me din chunne par KPI us din ke ho jaate hain (browser me, bina reload): har din ke numbers yahan ek JSON me jaate hain.
        by_day = lcal.group_by_day(acts, LOCAL_TZ, today)
        lead_cal["kpi"] = {iso: [[c["value"], c["sub"]] for c in kpi_cards(lead_cal["days"].get(iso, {}).get("n", 0), by_day.get(iso, []), len(leads), "on this day")]
                           for iso in sorted(set(by_day) | set(lead_cal["days"]))}
        lead_cal["kpi_empty"] = [[c["value"], c["sub"]] for c in kpi_cards(0, [], len(leads), "on this day")]       # jis din kuch hua hi nahi
        # scope = jo din server ne KPI me already dikhaya hai ("" = ek range, jaise last 7 days); range = us range ke din (calendar ke right panel ke liye)
        if rng == "today":
            scope = today.isoformat()
        elif rng == "custom" and not period["bad"] and period["from_value"] == period["to_value"]:
            scope = period["from_value"]
        else:
            scope = ""
        lead_cal["scope"] = scope
        lead_cal["range"] = {"label": period["label"], "title": period["label"][:1].upper() + period["label"][1:],
                             "from": period["since"].astimezone(LOCAL_TZ).date().isoformat() if period["since"] else "",
                             "to": (period["until"].astimezone(LOCAL_TZ).date() - timedelta(days=1)).isoformat() if period["until"] else today.isoformat()}
        pipeline = pipeline_tile(leads)
        hour = datetime.now(LOCAL_TZ).hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
        return render_template("overview.html", page="overview", rng=rng, period=period, kpis=kpis, greeting=greeting, pipeline=pipeline, lead_cal=lead_cal,
                               spark=sparkline(acts, today), today=today, active=active, campaigns_total=len(campaigns), **shell())

    @app.get("/products")
    @login_required
    def products():
        camps, leads = entries("campaign"), entries("lead")
        rows = []
        for p in sorted(entries("product"), key=lambda e: (e["data"].get("order", 999), e["data"].get("name", ""))):
            name = str(p["data"].get("name", "")).lower()
            rows.append({**p, "n_campaigns": sum(1 for c in camps if str(c["data"].get("product", "")).lower() == name and c["data"].get("status") == "active"),
                         "n_leads": sum(1 for lead in leads if str(lead["data"].get("product", "")).lower() == name)})
        return render_template("products.html", page="products", products=rows, **shell())

    # ------------------------------------------------------------------ owner's "Add lead" form (the owner's only write; same `lead` entry the agent writes)
    def form_csrf():
        if not session.get("form_csrf"):
            session["form_csrf"] = secrets.token_urlsafe(24)
        return session["form_csrf"]

    def campaign_options():
        out = []
        for c in entries("campaign"):
            if c["key"] and str(c["data"].get("status") or "active").lower() != "done":
                out.append({"key": c["key"], "name": str(c["data"].get("name") or c["key"]), "product": str(c["data"].get("product") or "")})
        return out

    def show_lead_form(values, errors=None, duplicate=None, status=200):
        camps = campaign_options()
        values = dict(values or {})
        values.setdefault("campaign", camps[0]["key"] if camps else "")
        values.setdefault("grade", "C")
        today = datetime.now(LOCAL_TZ).date()
        if not values.get("date"):
            values["date"] = (lf.parse_day(request.args.get("date"), today) or today).isoformat()
        back = "overview" if (request.values.get("from") or request.values.get("back")) == "overview" else ""
        added = request.args.get("added", type=int)
        added_lead = None
        if added:
            r = db().execute("SELECT * FROM entries WHERE id=? AND type='lead' AND deleted_at IS NULL", (added,)).fetchone()
            added_lead = row(r) if r else None
        dup_link = url_for("leads", lead=duplicate[0]) if duplicate else ""
        return render_template("lead_new.html", page="leads", v=values, errors=errors or {}, duplicate=duplicate, dup_link=dup_link, camps=camps, grades=lf.GRADES,
                               sources=lf.SOURCES, csrf=form_csrf(), added=added_lead, today=today.isoformat(), back=back, **shell()), status

    @app.route("/leads/new", methods=["GET", "POST"])
    @login_required
    def lead_new():
        if request.method == "GET":
            return show_lead_form({})
        sent, want = str(request.form.get("csrf", "")), str(session.get("form_csrf", ""))
        if not want or not hmac.compare_digest(sent.encode(), want.encode()):
            session.pop("form_csrf", None)
            return show_lead_form(request.form, {"form": "This page was open for too long. Please press Save again."}, None, 400)
        camps = campaign_options()
        today = datetime.now(LOCAL_TZ).date()
        values, errors, duplicate = lf.validate(request.form, entries("lead", LEADS_LIMIT), camps, today=today)
        if errors or duplicate:
            return show_lead_form(values, errors, duplicate, 400 if errors else 409)
        entry = lf.build_entry(values, camps, today=today.isoformat(),
                               peer_product=next((str(e["data"].get("product") or "") for e in entries("lead", LEADS_LIMIT)
                                                  if values["campaign"] and e["data"].get("campaign_key") == values["campaign"] and e["data"].get("product")), ""))
        c, err = clean(entry)
        if err:
            return show_lead_form(values, {"form": "This lead has too much text to save: " + err}, None, 400)
        ts = now_iso()
        created = ts                                                   # a lead put on an earlier day gets that day (noon IST) so every screen agrees
        if values["date"] != today.isoformat():
            created = backdated(datetime.fromisoformat(values["date"] + "T12:00:00").replace(tzinfo=LOCAL_TZ).isoformat()) or ts
        cur = db().execute("INSERT INTO entries(type,key,data,tags,created_at,updated_at) VALUES('lead',?,?,?,?,?)",
                           (entry["key"], json.dumps(c["data"], ensure_ascii=False), json.dumps(c["tags"]), created, ts))
        audit("owner", "create", cur.lastrowid, "lead (form)")
        db().commit()
        session["form_csrf"] = secrets.token_urlsafe(24)
        from_dashboard = request.form.get("back") == "overview"
        if request.form.get("then") == "another":
            args = {"added": cur.lastrowid, "date": values["date"]}
            if from_dashboard:
                args["from"] = "overview"
            return redirect(url_for("lead_new", **args))
        if from_dashboard:
            return redirect(url_for("overview") + "#day=" + values["date"])             # the dashboard calendar opens on that day
        return redirect(url_for("leads", lead=cur.lastrowid))

    @app.get("/leads")
    @login_required
    def leads():
        # Master-detail: left = list of leads, right = the selected lead's evidence, plan and contacts. Filters live in the URL (grade, campaign, status, product).
        camps, alias, world = lead_world()
        raw = [w["entry"] for w in world]
        raw_by_id = {e["id"]: e for e in raw}
        by_id = {w["entry"]["id"]: w for w in world}
        everyone = sorted((w["light"] for w in world), key=lv.sort_key)                    # list ke liye halka data; poora text sirf kholi hui lead ka
        shown_name = {c["key"]: str(c["data"].get("name") or c["key"]) for c in camps if c["key"]}
        grade, camp, status, product, tier, stage = (request.args.get(k, "all") for k in ("grade", "campaign", "status", "product", "tier", "stage"))
        stage = stage.lower() if stage.lower() in lv.PIPELINE_LABEL else "all"           # Overview ke Pipeline tile ke numbers yahin khulte hain
        grade = grade.upper() if grade.upper() in lv.GRADE_RANK else ("other" if grade.lower() == "other" else "all")
        tier = tier.lower() if tier.lower() in lv.TIER_RANK or tier.lower() == "none" else "all"
        camp_wanted = alias.get(camp.lower(), camp)
        msg = request.args.get("msg", "all")
        msg = msg if msg in dict(mv.MSG_FILTERS) else "all"
        city = request.args.get("city", "all")
        day = request.args.get("day", "")                                                    # "is din message gaya" (YYYY-MM-DD)
        day = day if re.match(r"^\d{4}-\d{2}-\d{2}$", day) else ""
        sort = "recent" if request.args.get("sort") == "recent" else "best"
        cur = {"tier": tier, "grade": grade, "campaign": camp, "status": status, "product": product, "stage": stage, "msg": msg, "city": city, "day": day, "sort": sort}

        def link(**kw):
            args = {k: v for k, v in {**cur, **kw}.items() if v and v not in ("all", "best")}
            return url_for("leads", **args)

        def fits(lead, skip=""):
            """Kya lead filters me aati hai? `skip` wala filter ignore hota hai - taaki us filter ke chips me har option ki sahi ginti dikhe."""
            facts = by_id[lead["id"]]["facts"]
            if skip != "msg" and msg != "all" and not mv.matches(facts, msg):
                return False
            if skip != "city" and city != "all" and lead["city"].lower() != city.lower():
                return False
            if day and not any(t.astimezone(LOCAL_TZ).date().isoformat() == day for t in facts["sent"]):
                return False
            if skip != "grade" and grade != "all" and not (lead["grade"] not in lv.GRADE_RANK if grade == "other" else lead["grade"] == grade):
                return False
            if skip != "tier" and tier != "all" and (lead["tier"] or "none") != tier:
                return False
            return ((skip == "campaign" or camp == "all" or lead["camp"].lower() == camp_wanted.lower())
                    and (skip == "status" or status == "all" or lead["status"] == status)
                    and (stage == "all" or lead["pipe"] == stage)
                    and (product == "all" or lead["product"].lower() == product.lower()))

        eng_by_slug = engagement_by_slug()                                                                   # one small entry per messaged lead (key = page slug)
        for lead in everyone:
            eng_entry = eng_by_slug.get(lead["slug"]) if lead["slug"] else None
            eng_data = eng_entry["data"] if eng_entry else None
            facts = by_id[lead["id"]]["facts"]
            lead["state"] = mv.short_state(facts, LOCAL_TZ)
            lead["last_at"] = max(facts["sent"] + facts["replies"]).timestamp() if facts["sent"] or facts["replies"] else 0
            lead["eng"] = lv.engagement_chip(eng_entry)
            lead["ticks"] = lv.journey(eng_data)["ticks"]                                                    # list row ki chhoti tick strip (WA / Mail / Page / Demo)
            lead["pipe"] = lv.pipeline_stage(raw_by_id[lead["id"]]["data"], eng_data)      # pipeline stage (lead["stage"] to plain-text status hai, usse mat takrao)
        shown = [lead for lead in everyone if fits(lead)]
        if sort == "recent":
            shown.sort(key=lambda lead: -lead["last_at"])
        msg_tabs = [(k, label, sum(1 for lead in everyone if fits(lead, "msg") and mv.matches(by_id[lead["id"]]["facts"], k))) for k, label in mv.MSG_FILTERS]
        cities = {}
        for lead in everyone:
            if lead["city"] and fits(lead, "city"):
                cities[lead["city"]] = cities.get(lead["city"], 0) + 1
        tier_counts = {t: sum(1 for lead in everyone if fits(lead, "tier") and (t == "all" or (lead["tier"] or "none") == t)) for t in ("all", "hungry", "warm", "cold", "none")}
        tier_tabs = ([("all", "All"), ("hungry", "Hungry"), ("warm", "Warm"), ("cold", "Cold")] + ([("none", "Not rated")] if tier_counts["none"] else [])) if any(lead["tier"] for lead in everyone) else []
        in_grade = lambda lead, g: g == "all" or (lead["grade"] not in lv.GRADE_RANK if g == "other" else lead["grade"] == g)  # noqa: E731
        grade_counts = {g: sum(1 for lead in everyone if fits(lead, "grade") and in_grade(lead, g)) for g in ("all", "A", "B", "C", "other")}
        grade_tabs = [("all", "All"), ("A", "Grade A"), ("B", "Grade B"), ("C", "Grade C")] + ([("other", "Rejected / not graded")] if grade_counts["other"] else [])
        campaign_opts, status_opts = {}, {}
        for lead in everyone:
            if lead["camp"]:
                campaign_opts.setdefault(lead["camp"], [shown_name.get(lead["camp"]) or lead["campaign"] or lead["camp"], 0])
            status_opts.setdefault(lead["status"], [lead["status_label"], 0])
        for lead in everyone:
            if fits(lead, "campaign") and lead["camp"]:
                campaign_opts[lead["camp"]][1] += 1
            if fits(lead, "status"):
                status_opts[lead["status"]][1] += 1
        wanted = request.args.get("lead", type=int)
        selected = next((lead for lead in everyone if lead["id"] == wanted), None) if wanted else None
        explicit = selected is not None
        selected = selected or (shown[0] if shown else None)
        if selected:
            selected = {**lv.prepare(raw_by_id[selected["id"]]), "camp": selected["camp"]}
            selected_eng = eng_by_slug.get(selected["slug"]) if selected["slug"] else None
            selected["eng"] = lv.prepare_engagement(selected_eng)
            selected["journey"] = lv.journey(selected_eng["data"] if selected_eng else None)
            w = by_id[selected["id"]]
            selected["state"] = mv.short_state(w["facts"], LOCAL_TZ)
            selected["steps"] = mv.steps(w["facts"], LOCAL_TZ, w["found"])
            selected["chat"] = mv.chat(w["facts"], w["messages"], LOCAL_TZ)
            selected["camp_name"] = shown_name.get(selected["camp"]) or selected["campaign"] or selected["camp"]
            selected["camp_id"] = next((c["id"] for c in camps if c["key"] == selected["camp"]), None)
            slug = str((raw_by_id[selected["id"]]["data"] or {}).get("page_slug") or "")
            if slug_re.match(slug):
                v = page_views().get(slug)
                selected["page"] = {"slug": slug, "url": "/p/" + slug, "views": v["views"] if v else 0, "last": relative_time(v["last"]) if v else "", "mobile": v["mobile"] if v else 0}
        return render_template("leads.html", page="leads", leads=shown, total=len(everyone), selected=selected, explicit=explicit, link=link, cur=cur,
                               sel_campaign=camp_wanted if camp != "all" else "all", grade_counts=grade_counts, tier_tabs=tier_tabs, tier_counts=tier_counts, grade_tabs=grade_tabs,
                               campaign_opts=campaign_opts, status_opts=status_opts, msg_tabs=msg_tabs, cities=sorted(cities.items(), key=lambda kv: (-kv[1], kv[0])),
                               stage_label=lv.PIPELINE_LABEL.get(stage, ""), filtered=any(v not in ("all", "", "best") for v in cur.values()), capped=len(raw) >= LEADS_LIMIT, limit=LEADS_LIMIT, **shell())

    def campaign_created(c):
        made = parse_ts(c["created_at"])
        return lcal._iso_day(c["data"].get("start")) or (made.astimezone(LOCAL_TZ).date() if made else None)

    @app.get("/campaigns")
    @login_required
    def campaigns():
        status = request.args.get("status", "all")
        status = status if status in STATUSES else "all"
        camps, _alias, world = lead_world()
        counts = {s: sum(1 for c in camps if c["data"].get("status", "draft") == s) for s in STATUSES}
        cards = []
        for c in camps:
            if status != "all" and c["data"].get("status", "draft") != status:
                continue
            mine = [w for w in world if c["key"] and w["light"]["camp"] == c["key"]]
            created = campaign_created(c)
            sends = [t for w in mine for t in w["facts"]["sent"]]
            cards.append({"id": c["id"], "key": c["key"], "data": c["data"], "name": c["data"].get("name") or c["key"], "status": c["data"].get("status", "draft"),
                          "created": mv.day_label(created) if created else "", "sort": (c["data"].get("status") != "active", -(created.toordinal() if created else 0)),
                          "n": mv.totals([w["facts"] for w in mine]), "last_sent": mv.day_label(max(sends).astimezone(LOCAL_TZ).date()) if sends else ""})
        cards.sort(key=lambda x: x["sort"])
        return render_template("campaigns.html", page="campaigns", cards=cards, status=status, counts=counts, total=len(camps), **shell())

    @app.get("/campaigns/<int:cid>")
    @login_required
    def campaign_detail(cid):
        camps, _alias, world = lead_world()
        c = next((x for x in camps if x["id"] == cid), None)
        if c is None:
            abort(404)
        data = c["data"]
        mine = [w for w in world if c["key"] and w["light"]["camp"] == c["key"]]
        today = datetime.now(LOCAL_TZ).date()
        created = campaign_created(c)
        rows = [({"id": w["entry"]["id"], "name": w["light"]["name"], "city": w["light"]["city"], "state": mv.short_state(w["facts"], LOCAL_TZ)}, w["found"], w["facts"]) for w in mine]
        days = mv.campaign_days(rows, LOCAL_TZ)
        try:
            chosen = date.fromisoformat(request.args.get("day", ""))
            if not 2020 <= chosen.year <= 2100:
                raise ValueError("year")
        except ValueError:
            chosen = max((d for d in days if d <= today), default=today)
        year, month = cv.parse_month(request.args.get("m") or "%04d-%02d" % (chosen.year, chosen.month), today)
        grid = cv.build_month(year, month, [], today)
        weeks = []
        for week in grid["weeks"]:
            cells = []
            for cell in week["days"]:
                d = date.fromisoformat(cell["date"])
                box = days.get(d) or {}
                cells.append({"num": cell["num"], "in_month": cell["in_month"], "today": cell["is_today"], "iso": d.isoformat() if d else "",
                              "created": bool(d) and d == created, "chosen": d == chosen, **{k: len(box.get(k, [])) for k in ("found", "sent", "seen", "reply")}})
            weeks.append(cells)
        box = days.get(chosen) or {}
        day_lists = [("found", "Leads found", box.get("found", [])), ("sent", "Message sent", box.get("sent", [])), ("seen", "Seen", box.get("seen", [])), ("reply", "Replied", box.get("reply", []))]
        history = [{"day": mv.day_label(d), "iso": d.isoformat(), "m": "%04d-%02d" % (d.year, d.month), **{k: len(v) for k, v in days[d].items()}} for d in sorted(days, reverse=True)]
        view = {"id": c["id"], "key": c["key"], "data": data, "name": data.get("name") or c["key"], "status": data.get("status", "draft"), "created": mv.day_label(created) if created else ""}
        return render_template("campaign.html", page="campaigns", c=view, n=mv.totals([w["facts"] for w in mine]), weeks=weeks, label=grid["label"], weekdays=grid["weekdays"],
                               prev=grid["prev"], nxt=grid["next"], day_label=mv.day_label(chosen), chosen=chosen.isoformat(), day_lists=day_lists, history=history, **shell())

    # ------------------------------------------------------------------ agent API (bearer key, writes only through here)
    def api_auth(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            key = app.config["API_KEY"]
            sent = request.headers.get("Authorization", "")
            if not key or len(key) < 24:
                return jsonify(error="api_disabled"), 503
            if not (sent.startswith("Bearer ") and hmac.compare_digest(sent[7:].encode(), key.encode())):
                return jsonify(error="unauthorized"), 401
            return fn(*a, **kw)
        return wrapper

    def shape_ok(value, depth=0, counter=None):
        """False agar data bahut gehra hai, kisi list me MAX_LIST se zyada items hain, ya kul MAX_NODES se zyada values hain."""
        counter = counter if counter is not None else [0]
        counter[0] += 1
        if counter[0] > MAX_NODES or depth > MAX_DEPTH:
            return False
        if isinstance(value, dict):
            return all(shape_ok(v, depth + 1, counter) for v in value.values())
        if isinstance(value, list):
            return len(value) <= MAX_LIST and all(shape_ok(v, depth + 1, counter) for v in value)
        return True

    def clean(body):
        if not isinstance(body, dict):
            return None, "body must be a JSON object"
        data = body.get("data", {})
        tags = body.get("tags", [])
        if not isinstance(data, dict) or len(json.dumps(data)) > 65536:
            return None, "data must be an object up to 64 KB"
        if not shape_ok(data):
            return None, "data is nested too deeply (max %d levels), a list is longer than %d items, or there are more than %d values" % (MAX_DEPTH, MAX_LIST, MAX_NODES)
        if not isinstance(tags, list) or len(tags) > 20 or not all(isinstance(t, str) and 0 < len(t) <= 40 for t in tags):
            return None, "tags must be a list of up to 20 short strings"
        return {"data": data, "tags": tags}, None

    @app.get("/v1/health")
    def health():
        return jsonify(ok=True, time=now_iso())

    @app.get("/v1/pageviews")
    @api_auth
    def api_pageviews():
        return jsonify(items=page_views())

    @app.get("/v1/entries")
    @api_auth
    def api_list():
        sql, args = "SELECT * FROM entries WHERE deleted_at IS NULL", []
        if request.args.get("type"):
            sql += " AND type=?"
            args.append(request.args["type"])
        if request.args.get("key"):
            sql += " AND key=?"
            args.append(request.args["key"])
        sql += " ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?"
        try:
            limit = max(1, min(int(request.args.get("limit", 100) or 100), 500))
            offset = max(0, int(request.args.get("offset", 0) or 0))                    # paging: the sync reads ALL email events, 500 at a time
        except ValueError:
            return jsonify(error="invalid_request", detail="limit and offset must be numbers"), 400
        args += [limit, offset]
        items = [row(r) for r in db().execute(sql, args).fetchall()]
        if request.args.get("tag"):
            items = [i for i in items if request.args["tag"] in i["tags"]]
        return jsonify(items=items)

    @app.post("/v1/entries")
    @api_auth
    def api_upsert():
        body = request.get_json(silent=True)
        c, err = clean(body)
        etype, key = (body or {}).get("type", "") if isinstance(body, dict) else "", (body or {}).get("key") if isinstance(body, dict) else None
        if err or not TYPE_RE.match(str(etype)) or (key is not None and not (isinstance(key, str) and 0 < len(key) <= 120)):
            return jsonify(error="invalid_request", detail=err or "type must look like 'campaign'; key is an optional string up to 120 chars"), 400
        ts, existing = now_iso(), None
        if key is not None:
            existing = db().execute("SELECT id FROM entries WHERE type=? AND key=? AND deleted_at IS NULL", (etype, key)).fetchone()
        if existing:
            db().execute("UPDATE entries SET data=?, tags=?, updated_at=? WHERE id=?", (json.dumps(c["data"], ensure_ascii=False), json.dumps(c["tags"]), ts, existing["id"]))
            eid, action = existing["id"], "update"
        else:
            created = backdated(body.get("created_at")) or ts          # only when the entry is CREATED; an update never changes it
            cur = db().execute("INSERT INTO entries(type,key,data,tags,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                               (etype, key, json.dumps(c["data"], ensure_ascii=False), json.dumps(c["tags"]), created, ts))
            eid, action = cur.lastrowid, "create"
        audit("agent", action, eid, etype)
        db().commit()
        return jsonify(row(db().execute("SELECT * FROM entries WHERE id=?", (eid,)).fetchone())), 200 if existing else 201

    @app.route("/v1/entries/<int:eid>", methods=["GET", "PATCH", "DELETE"])
    @api_auth
    def api_one(eid):
        r = db().execute("SELECT * FROM entries WHERE id=? AND deleted_at IS NULL", (eid,)).fetchone()
        if not r:
            return jsonify(error="not_found"), 404
        if request.method == "GET":
            return jsonify(row(r))
        if request.method == "DELETE":
            db().execute("UPDATE entries SET deleted_at=?, updated_at=? WHERE id=?", (now_iso(), now_iso(), eid))
            audit("agent", "delete", eid, r["type"])
            db().commit()
            return jsonify(ok=True)
        body = request.get_json(silent=True)
        c, err = clean(body)
        if err:
            return jsonify(error="invalid_request", detail=err), 400
        merged = {**json.loads(r["data"] or "{}"), **c["data"]}                       # PATCH = shallow merge of data
        if len(json.dumps(merged)) > 65536 or not shape_ok(merged):                 # merge ke baad bhi wahi limit, warna entry PATCH-PATCH karke phool jaati hai
            return jsonify(error="invalid_request", detail="the merged data would be over 64 KB or too deeply nested"), 400
        tags = c["tags"] if isinstance(body, dict) and "tags" in body else json.loads(r["tags"] or "[]")
        db().execute("UPDATE entries SET data=?, tags=?, updated_at=? WHERE id=?", (json.dumps(merged, ensure_ascii=False), json.dumps(tags), now_iso(), eid))
        audit("agent", "patch", eid, r["type"])
        db().commit()
        return jsonify(row(db().execute("SELECT * FROM entries WHERE id=?", (eid,)).fetchone()))

    # ------------------------------------------------------------------ Resend webhook (PUBLIC route: the Svix signature is the only gate)
    def hook_secret():
        """The webhook secret, read FRESH from the env file on every call (a secret saved or rotated by set_vps_secret.ps1 works without a restart); the process environment
        is only the fallback when the file has no such line (tests, other setups)."""
        try:
            for line in Path(os.environ.get("CONSOLE_ENV_FILE", "/opt/agent-console/.env")).read_text(encoding="utf-8").splitlines():
                if line.startswith("CONSOLE_RESEND_WEBHOOK_SECRET="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
        except OSError:
            pass
        return os.environ.get("CONSOLE_RESEND_WEBHOOK_SECRET", "").strip()

    def store_email_event(key, created_at, data):
        """One `email_event` entry per webhook call, upserted by the Svix message id (Resend's retries cannot duplicate it); created_at = the real event time."""
        ts = now_iso()
        found = db().execute("SELECT id FROM entries WHERE type='email_event' AND key=? AND deleted_at IS NULL", (key,)).fetchone()
        if found:
            db().execute("UPDATE entries SET data=?, updated_at=? WHERE id=?", (json.dumps(data, ensure_ascii=False), ts, found["id"]))
            eid = found["id"]
        else:
            cur = db().execute("INSERT INTO entries(type,key,data,tags,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                               ("email_event", key, json.dumps(data, ensure_ascii=False), "[]", backdated(created_at) or ts, ts))
            eid = cur.lastrowid
        audit("resend", "event", eid, "email_event")
        db().commit()

    @app.post("/hooks/resend")
    def resend_webhook():
        if (request.content_length or 0) > email_hooks.MAX_BODY:
            return jsonify(ok=False, detail="body too large"), 400
        status, detail = email_hooks.handle(request.get_data(cache=False), request.headers, hook_secret(), store_email_event)
        return jsonify(ok=status == 200, detail=detail), status

    return app


app = create_app() if os.environ.get("CONSOLE_AUTOSTART", "1") == "1" else None

if __name__ == "__main__":
    (app or create_app()).run(host="127.0.0.1", port=int(os.environ.get("CONSOLE_PORT", "5010")))
