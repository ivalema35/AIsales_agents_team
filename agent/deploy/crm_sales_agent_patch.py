# -*- coding: utf-8 -*-
"""Server par chalta hai (vps_crm_sales_agent.sh se): CRM ki 5 maujooda files me WhatsApp SALES AGENT ke hooks jodta hai. Exact-string anchors:
agar server ki file local se alag nikli to assert fail hota hai AUR KUCH BADALTA NAHI (script pehle ek temp copy par yahi chalati hai).
Idempotent: dobara chalane par jo pehle se laga hai use chhod deta hai.   usage: CRM_DIR=/path/to/backend python3 crm_sales_agent_patch.py"""
import os
import sys
from pathlib import Path

B = Path(os.environ.get("CRM_DIR", "/home/sales.ivinfotech.com/aisales/backend"))


def _write(path, text):
    """Python 3.9 on the server: Path.write_text has no newline= argument."""
    with open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def edit(rel, pairs, marker):
    p = B / rel
    s = p.read_text(encoding="utf-8")
    if marker in s:
        print("already patched:", rel)
        return
    for a, b in pairs:
        if s.count(a) != 1:
            sys.exit("ANCHOR MISMATCH in %s (found %d times): %s" % (rel, s.count(a), a[:90]))
        s = s.replace(a, b)
    _write(p, s)
    print("patched:", rel)


MODELS_ADD = '''


# 45. SALES AGENT MESSAGES -- the WhatsApp sales agent's conversation log (services/sales_agent.py).
class SalesAgentMessage(Base):
    __tablename__ = "sales_agent_messages"
    __table_args__ = (UniqueConstraint("wamid", "direction"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String, nullable=False)          # 91XXXXXXXXXX
    direction = Column(String, nullable=False)      # in | out
    kind = Column(String)
    text = Column(Text)
    wamid = Column(String)
    status = Column(String, nullable=False, default="done")   # in: pending | processing | done | skipped ; out: sent | failed
    note = Column(String)
    ts = Column(String, nullable=False)


# 46. SALES AGENT STATE -- one row per lead number (stage, language, counters, the per-number processing lock).
class SalesAgentState(Base):
    __tablename__ = "sales_agent_state"
    phone = Column(String, primary_key=True)
    project_key = Column(String)
    lead_name = Column(String)
    lang = Column(String)
    stage = Column(String, nullable=False, default="new")
    summary = Column(Text)
    processing_since = Column(String)
    owner_test = Column(Integer, default=0)
    first_inbound_at = Column(String)
    last_inbound_at = Column(String)
    last_reply_at = Column(String)
    replies_total = Column(Integer, default=0)
    updated_at = Column(String, nullable=False)


# 47. SALES AGENT LOG -- one row per agent run (cost caps, debugging).
class SalesAgentLog(Base):
    __tablename__ = "sales_agent_log"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts = Column(String, nullable=False)
    phone = Column(String)
    model = Column(String)
    steps = Column(Integer)
    tokens = Column(Integer)
    ms = Column(Integer)
    tools = Column(String)
    outcome = Column(String)
    error = Column(Text)
'''

SCHEMA_ADD = '''-- Table 45 -- WhatsApp SALES AGENT conversation log (services/sales_agent.py): every lead message the agent must answer
-- (in: pending -> processing -> done | skipped) and every reply it sent (out: sent | failed). UNIQUE (wamid, direction): a webhook retry is ignored.
CREATE TABLE IF NOT EXISTS sales_agent_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    phone      TEXT NOT NULL,
    direction  TEXT NOT NULL,
    kind       TEXT,
    text       TEXT,
    wamid      TEXT,
    status     TEXT NOT NULL DEFAULT 'done',
    note       TEXT,
    ts         TEXT NOT NULL,
    UNIQUE (wamid, direction)
);

-- Table 46 -- one row per lead number the sales agent talks to (stage, language, counters, the processing lock).
CREATE TABLE IF NOT EXISTS sales_agent_state (
    phone            TEXT PRIMARY KEY,
    project_key      TEXT,
    lead_name        TEXT,
    lang             TEXT,
    stage            TEXT NOT NULL DEFAULT 'new',
    summary          TEXT,
    processing_since TEXT,
    owner_test       INTEGER DEFAULT 0,
    first_inbound_at TEXT,
    last_inbound_at  TEXT,
    last_reply_at    TEXT,
    replies_total    INTEGER DEFAULT 0,
    updated_at       TEXT NOT NULL
);

-- Table 47 -- one row per agent run (model, steps, tokens, time, tools used, outcome) for cost caps and debugging.
CREATE TABLE IF NOT EXISTS sales_agent_log (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      TEXT NOT NULL,
    phone   TEXT,
    model   TEXT,
    steps   INTEGER,
    tokens  INTEGER,
    ms      INTEGER,
    tools   TEXT,
    outcome TEXT,
    error   TEXT
);

CREATE INDEX IF NOT EXISTS idx_sales_agent_messages_phone ON sales_agent_messages (phone, id);
CREATE INDEX IF NOT EXISTS idx_sales_agent_messages_pending ON sales_agent_messages (direction, status, ts);
CREATE INDEX IF NOT EXISTS idx_sales_agent_log_ts ON sales_agent_log (ts);
'''

POLLER_FN = '''def _sales_agent_sweeper(interval_seconds=30):
    """Safety net for the WhatsApp sales agent (services/sales_agent.py): the webhook only queues a lead's message and answers it in a background thread; if that
    thread died (restart, crash), this loop picks the queued message up within ~30 s. Cheap when there is nothing to do; never raises."""
    from services import sales_agent
    while True:
        try:
            sales_agent.sweep()
        except Exception:  # noqa: BLE001
            logger.exception("sales agent sweeper failed")
        time.sleep(interval_seconds)


'''

# ---- api/inbound.py: import + owner commands + the two lead hooks
edit("api/inbound.py", [
    ("from services import demo_responder, owner_channel, wa_tracking",
     "from services import demo_responder, owner_channel, sales_agent, wa_tracking"),
    ("                            demo_responder.after_owner_message(db, msg, outcome)\n",
     "                            demo_responder.after_owner_message(db, msg, outcome)\n"
     "                            sales_agent.after_owner_message(db, msg, outcome)       # AGENT ON/OFF/TEST/STATUS/RUN; never raises\n"),
    ("        demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)\n        return\n",
     "        demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)\n"
     "        sales_agent.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)       # free-text answers (queues only; never raises)\n        return\n"),
    ("                   keep_unknown_sender=trusted)\n    demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)\n",
     "                   keep_unknown_sender=trusted)\n    demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)\n"
     "    sales_agent.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)           # free-text answers (queues only; never raises)\n"),
], "sales_agent.maybe_handle_lead_message")

# ---- services/owner_channel.py: AGENT commands
edit("services/owner_channel.py", [
    ('_DEMO_RUN_RE = re.compile(r"^\\s*demo\\s+run(\\s+.{1,80}?)?\\s*[.!]*\\s*$", re.IGNORECASE)',
     '_DEMO_RUN_RE = re.compile(r"^\\s*demo\\s+run(\\s+.{1,80}?)?\\s*[.!]*\\s*$", re.IGNORECASE)\n'
     '# The WhatsApp SALES AGENT\'s switch (services/sales_agent.py): AGENT ON / OFF / TEST / STATUS, and AGENT RUN <text> (the owner tests it from his own phone).\n'
     '_AGENT_MODE_RE = re.compile(r"^\\s*agent\\s+(on|off|test|status)\\s*[.!]*\\s*$", re.IGNORECASE)\n'
     '_AGENT_RUN_RE = re.compile(r"^\\s*agent\\s+run\\s+.{1,300}$", re.IGNORECASE | re.DOTALL)'),
    ('    if _DEMO_RUN_RE.match(message):\n        return "demo-run"\n',
     '    if _DEMO_RUN_RE.match(message):\n        return "demo-run"\n\n'
     '    match = _AGENT_MODE_RE.match(message)\n    if match:\n        word = match.group(1).lower()\n'
     '        if word != "status":                                # status never changes the mode\n'
     '            agent_service.set_flag(db, "sales_agent_mode", word, "owner:" + wamid)\n        return "agent-" + word\n\n'
     '    if _AGENT_RUN_RE.match(message):\n        return "agent-run"\n'),
], "_AGENT_MODE_RE")

# ---- database/models.py + schema.sql: three new tables
m = B / "database/models.py"
ms = m.read_text(encoding="utf-8")
if "class SalesAgentMessage" in ms:
    print("already patched: database/models.py")
else:
    _write(m, ms.rstrip("\n") + MODELS_ADD)
    print("patched: database/models.py")
edit("database/schema.sql", [
    ("CREATE INDEX IF NOT EXISTS idx_demo_sessions_phone ON demo_sessions (phone, status, updated_at);",
     SCHEMA_ADD + "CREATE INDEX IF NOT EXISTS idx_demo_sessions_phone ON demo_sessions (phone, status, updated_at);"),
], "sales_agent_messages")

# ---- jobs/inbound_poller.py: the safety-net sweeper thread
edit("jobs/inbound_poller.py", [
    ("import re\nimport time\n", "import re\nimport threading\nimport time\n"),
    ("def run_forever(poll_interval=None):\n", POLLER_FN + "def run_forever(poll_interval=None):\n"),
    ("    beat_standalone(HEARTBEAT_NAME, status=\"RUNNING\", is_startup=True,\n                    expected_interval_seconds=poll_interval)\n\n    while True:",
     "    beat_standalone(HEARTBEAT_NAME, status=\"RUNNING\", is_startup=True,\n                    expected_interval_seconds=poll_interval)\n"
     "    threading.Thread(target=_sales_agent_sweeper, name=\"sales-agent-sweeper\", daemon=True).start()\n\n    while True:"),
], "_sales_agent_sweeper")

# ---- database/db_config.py: no parameter values in SQL errors / logs (phone numbers and lead messages must not end up in log files)
edit("database/db_config.py", [
    ('    connect_args={"check_same_thread": False},   # sessions opened per worker thread\n    future=True,\n)',
     '    connect_args={"check_same_thread": False},   # sessions opened per worker thread\n    future=True,\n'
     '    hide_parameters=True,   # SQL errors/logs must not print values (phone numbers, lead messages) -- only the statement\n)'),
], "hide_parameters=True")
print("sales agent patch done")
