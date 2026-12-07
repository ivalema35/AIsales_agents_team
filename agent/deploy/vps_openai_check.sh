# Server par chalta hai (vps_run.sh se): OpenAI key ka chhota test - kaun se models milte hain, aur ek tool-calling wala 1-line completion chalta hai ya nahi. Key print nahi hoti. Kharcha ~0 (kuch tokens).
B=/home/sales.ivinfotech.com/aisales/backend
cd $B && ./venv/bin/python - <<'PY'
import re, json, time
env = open(".env", encoding="utf-8").read()
key = re.search(r"^OPENAI_API_KEY=(.+)$", env, re.M).group(1).strip().strip('"').strip("'")
from openai import OpenAI
c = OpenAI(api_key=key, timeout=30)
try:
    ids = sorted(m.id for m in c.models.list().data)
    print("models total:", len(ids))
    print("gpt/o models:", [i for i in ids if i.startswith(("gpt", "o1", "o3", "o4"))][:60])
except Exception as e:
    print("models.list failed:", type(e).__name__, str(e)[:200])
tools = [{"type": "function", "function": {"name": "get_time", "description": "returns the time", "parameters": {"type": "object", "properties": {}, "required": []}}}]
for model in ("gpt-5.4-mini", "gpt-5.4", "gpt-5-mini", "gpt-4.1-mini", "gpt-4o-mini"):
    t0 = time.time()
    try:
        r = c.chat.completions.create(model=model, messages=[{"role": "user", "content": "What time is it? Use the tool."}], tools=tools, max_completion_tokens=200)
        m = r.choices[0].message
        print("%-14s OK %.1fs tool_calls=%s finish=%s usage=%s" % (model, time.time() - t0, [t.function.name for t in (m.tool_calls or [])], r.choices[0].finish_reason, getattr(r.usage, "total_tokens", None)))
    except Exception as e:
        print("%-14s FAIL %s: %s" % (model, type(e).__name__, str(e)[:140].replace("\n", " ")))
PY
