# -*- coding: utf-8 -*-
"""Server par chalta hai (vps_crm_demo.sh se): CRM ki 5 maujooda files me demo responder ke hooks jodta hai. Exact-string anchors:
agar server ki file local se alag nikli to assert fail hota hai AUR KUCH BADALTA NAHI (script pehle ek temp copy par yahi chalati hai).
Idempotent: dobara chalane par jo pehle se laga hai use chhod deta hai.   usage: CRM_DIR=/path/to/backend python3 crm_demo_patch.py"""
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
            sys.exit("ANCHOR MISMATCH in %s (found %d times): %s" % (rel, s.count(a), a[:80]))
        s = s.replace(a, b)
    _write(p, s)
    print("patched:", rel)


MODELS_ADD = '''


# 43. DEMO SESSIONS -- the WhatsApp demo responder (services/demo_responder.py). One row per demo conversation.
class DemoSession(Base):
    __tablename__ = "demo_sessions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String, nullable=False)          # 91XXXXXXXXXX
    project_key = Column(String)                    # key in services/demo_projects.json, or "generic"
    project_name = Column(String)                   # OUR name for the project (never the lead's typed words)
    step = Column(String, nullable=False)           # budget | type | time | slot | cta
    answers = Column(Text)                          # JSON of the chosen options
    status = Column(String, nullable=False, default="active")   # active | done | stopped | handed_off | expired
    last_q = Column(String)                         # wamid of the last question we sent (a tap on an OLDER question is ignored)
    unrecognised = Column(Integer, default=0)
    msgs_sent = Column(Integer, default=0)
    needs_resend = Column(Integer, default=0)       # 1 = the last send failed: the next message from the lead resends the question
    source = Column(String)                         # button | text | owner
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)
    last_inbound_at = Column(String)


# 44. DEMO SEEN -- wamids already handled by the demo responder (UNIQUE = a webhook retry is ignored, nothing is sent twice).
class DemoSeen(Base):
    __tablename__ = "demo_seen"
    wamid = Column(String, primary_key=True)
    ts = Column(String)
'''

SCHEMA_ADD = '''-- Table 43 -- WhatsApp demo responder conversations (services/demo_responder.py).
CREATE TABLE IF NOT EXISTS demo_sessions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    phone            TEXT NOT NULL,
    project_key      TEXT,
    project_name     TEXT,
    step             TEXT NOT NULL,
    answers          TEXT,
    status           TEXT NOT NULL DEFAULT 'active',
    last_q           TEXT,
    unrecognised     INTEGER DEFAULT 0,
    msgs_sent        INTEGER DEFAULT 0,
    needs_resend     INTEGER DEFAULT 0,
    source           TEXT,
    created_at       TEXT NOT NULL,
    updated_at       TEXT NOT NULL,
    last_inbound_at  TEXT
);

-- Table 44 -- inbound wamids the demo responder already handled (UNIQUE = a retried webhook is ignored).
CREATE TABLE IF NOT EXISTS demo_seen (
    wamid  TEXT PRIMARY KEY,
    ts     TEXT
);

CREATE INDEX IF NOT EXISTS idx_demo_sessions_phone ON demo_sessions (phone, status, updated_at);
-- at most ONE open demo per number: two workers or a double tap cannot start a second one.
CREATE UNIQUE INDEX IF NOT EXISTS uq_demo_active_phone ON demo_sessions (phone) WHERE status = 'active';

'''

# ---- models: append two classes
p = B / "database" / "models.py"
s = p.read_text(encoding="utf-8")
if "class DemoSession" in s:
    print("already patched: database/models.py")
else:
    _write(p, s.rstrip("\n") + MODELS_ADD)
    print("patched: database/models.py")

# ---- schema.sql
edit("database/schema.sql", [("-- INDEXES\n", SCHEMA_ADD + "-- INDEXES\n")], "demo_sessions")

# ---- config.py
edit("config.py", [('    OWNER_WHATSAPP_NUMBERS = os.getenv("OWNER_WHATSAPP_NUMBERS", "")',
                    '    OWNER_WHATSAPP_NUMBERS = os.getenv("OWNER_WHATSAPP_NUMBERS", "")\n'
                    '    # WhatsApp demo responder (services/demo_responder.py): in TEST mode only the owner and these numbers get the demo.\n'
                    '    DEMO_TEST_NUMBERS = os.getenv("DEMO_TEST_NUMBERS", "")\n'
                    '    DEMO_PROJECTS_PATH = os.getenv("DEMO_PROJECTS_PATH", "")')], "DEMO_TEST_NUMBERS")

# ---- owner commands
edit("services/owner_channel.py", [
    ('''_RESUME_RE = re.compile(r"^\\s*(resume all|resume)\\s*[.!]*\\s*$", re.IGNORECASE)''',
     '''_RESUME_RE = re.compile(r"^\\s*(resume all|resume)\\s*[.!]*\\s*$", re.IGNORECASE)
# The WhatsApp demo responder (services/demo_responder.py): ON is the dangerous direction, so every switch must be the WHOLE message.
_DEMO_MODE_RE = re.compile(r"^\\s*demo\\s+(on|off|test|status|stop)\\s*[.!]*\\s*$", re.IGNORECASE)
_DEMO_RUN_RE = re.compile(r"^\\s*demo\\s+run(\\s+.{1,80}?)?\\s*[.!]*\\s*$", re.IGNORECASE)'''),
    ('''    if _RESUME_RE.match(message):
        agent_service.set_flag(db, agent_service.PAUSED_FLAG, "0", "owner:" + wamid)
        return "resumed"
''', '''    if _RESUME_RE.match(message):
        agent_service.set_flag(db, agent_service.PAUSED_FLAG, "0", "owner:" + wamid)
        return "resumed"

    match = _DEMO_MODE_RE.match(message)
    if match:
        word = match.group(1).lower()
        if word not in ("status", "stop"):                  # status / stop never change the mode (stop ends the owner's own test run)
            agent_service.set_flag(db, "demo_mode", word, "owner:" + wamid)
        return "demo-" + word

    if _DEMO_RUN_RE.match(message):
        return "demo-run"
'''),
], "_DEMO_MODE_RE")

# ---- webhook hooks
edit("api/inbound.py", [
    ('''from services import owner_channel
''', '''from services import demo_responder, owner_channel
'''),
    ('''                            owner_channel.handle_owner_message(db, msg)
''', '''                            outcome = owner_channel.handle_owner_message(db, msg)
                            # The WhatsApp demo responder's owner commands (DEMO ON/OFF/TEST/STATUS/RUN) and an owner-run demo.
                            # Never raises; never touches the approval path above.
                            demo_responder.after_owner_message(db, msg, outcome)
'''),
    ('''    if kind in ("button", "interactive"):
        _handle_quick_reply(db, msg, kind, body, sender, message_id, trusted)
        return

    # Typed text goes exactly the way it always did. Voice notes, images, documents,
    # locations etc. used to be dropped; now they are stored as a placeholder ("[voice note]").
    record_inbound(db, "WHATSAPP", sender, message_id, body, kind=kind, caption=caption,
                   keep_unknown_sender=trusted)
''', '''    if kind in ("button", "interactive"):
        _handle_quick_reply(db, msg, kind, body, sender, message_id, trusted)
        # AFTER the normal handling (so a STOP is already suppressed): the demo responder may answer. Never raises.
        demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)
        return

    # Typed text goes exactly the way it always did. Voice notes, images, documents,
    # locations etc. used to be dropped; now they are stored as a placeholder ("[voice note]").
    record_inbound(db, "WHATSAPP", sender, message_id, body, kind=kind, caption=caption,
                   keep_unknown_sender=trusted)
    demo_responder.maybe_handle_lead_message(db, msg, sender, kind, body, trusted)
'''),
], "demo_responder")
print("done")

# ---- WhatsApp delivery/read tracking for agent-sent templates (second patch of api/inbound.py; separate marker)
edit("api/inbound.py", [
    ('from services import demo_responder, owner_channel\n', 'from services import demo_responder, owner_channel, wa_tracking\n'),
    ("    if not log:\n        # A status callback for a message sent before this tracking existed, or one this\n        # system didn't send -- nothing to attach it to, not an error.\n        return\n", '    if not log:\n        # Not a message the CRM itself sent. If the AGENT sent it (a template from agent/tools/wa.py), keep the delivered / read /\n        # failed status as an event (services/wa_tracking.py): Meta sends each status once, so it is lost if not stored now.\n        wa_tracking.record_agent_message_status(db, status)\n        return\n'),
], "wa_tracking")
print("done (tracking)")
