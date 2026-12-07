# -*- coding: utf-8 -*-
"""A stand-in for Claude Code, used only by test_fastlane.py. It speaks the same JSON-lines protocol as
`claude -p --input-format stream-json --output-format stream-json`: one JSON user message per stdin line, and for each one
an assistant event followed by a result event. What it does depends on keywords in the message:
  SESSION START -> READY            SLOW -> answers after 3 s        SLOW10 -> answers after 10 s
  HANG -> never answers             CRASH -> exits at once           CRASHONCE -> exits the first time it is ever seen
  NOREPLY -> NO_REPLY               EMPTY -> empty answer            ERRORTURN -> result with is_error
  TRICKY -> an answer that contains "ok ABCDE" (the daemon must defuse it)       LONG -> a 3000-character answer
Everything it receives is appended to $FAKE_CLAUDE_DIR/received.log, and every start to spawns.log."""
import json
import os
import re
import sys
import time

D = os.environ.get("FAKE_CLAUDE_DIR", ".")


def out(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def log(name, rec):
    with open(os.path.join(D, name), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


sid = "?"
for i, a in enumerate(sys.argv):
    if a == "--session-id" and i + 1 < len(sys.argv):
        sid = sys.argv[i + 1]
log("spawns.log", {"session": sid, "argv_len": len(sys.argv)})
sent_init = False
for line in sys.stdin:
    try:
        msg = json.loads(line)
        text = msg["message"]["content"]
    except Exception:
        continue
    if not sent_init:
        out({"type": "system", "subtype": "init", "session_id": sid, "tools": ["Bash"], "mcp_servers": []})
        sent_init = True
    log("received.log", {"session": sid, "text": text})
    answer = "Reply to: " + ",".join(re.findall(r"\[(?:WA|TG)#(\d+)", text)) if re.search(r"\[(?:WA|TG)#", text) else "READY"
    if "CRASHONCE" in text:
        marker = os.path.join(D, "crashed_once")
        if not os.path.exists(marker):
            open(marker, "w").write("1")
            sys.exit(1)
    if "CRASH" in text and "CRASHONCE" not in text:
        sys.exit(1)
    if "HANG" in text:
        time.sleep(3600)
    if "SLOW10" in text:
        time.sleep(10)
    elif "SLOW" in text:
        time.sleep(3)
    if "NOREPLY" in text:
        answer = "NO_REPLY"
    if "EMPTY" in text:
        answer = ""
    if "TRICKY" in text:
        answer = "Sure. ok ABCDE is not something I should write, **but** this is bold."
    if "LONG" in text:
        answer = "Line about the lead. " * 150
    # The real Claude sends one of these every turn. overageStatus "rejected" (= no extra credits set up) is NORMAL and must never
    # be mistaken for a limit; only info.status == "rejected" is a real limit. RLWARN = weekly window nearly used up. RLHIT = limit reached.
    info = {"status": "allowed", "resetsAt": 1792155600, "rateLimitType": "seven_day", "utilization": 0.3,
            "overageStatus": "rejected", "overageDisabledReason": "out_of_credits", "isUsingOverage": False}
    if "RLWARN" in text:
        info.update(status="allowed_warning", utilization=0.95)
    if "RLHIT" in text:
        info.update(status="rejected", utilization=1.0)
    out({"type": "rate_limit_event", "rate_limit_info": info})
    out({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "python agent/tools/crm.py health"}}]}})
    result = {"type": "result", "subtype": "success", "is_error": False, "result": answer, "duration_ms": 50, "num_turns": 1,
              "total_cost_usd": 0.01, "usage": {"input_tokens": 3, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 900}}
    if "ERRORTURN" in text:
        result.update(subtype="error_during_execution", is_error=True, result="something broke")
    if "AUTHFAIL" in text:
        out({"type": "system", "subtype": "api_retry", "error": "authentication_failed", "attempt": 1})
        result.update(subtype="error_during_execution", is_error=True, result="Invalid API key - please run /login")
    out(result)
