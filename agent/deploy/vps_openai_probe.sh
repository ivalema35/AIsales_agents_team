# Server par chalta hai (vps_run.sh se): SIRF PADHTA HAI - sales CRM ke .env me OpenAI/LLM ki settings ke NAAM aur "set / not set" (key kabhi print nahi hoti), model ka naam, python version, installed openai package.
B=/home/sales.ivinfotech.com/aisales/backend
echo "== LLM-related settings in $B/.env (values hidden except non-secret model/provider names)"
grep -E "^[A-Z_]*(OPENAI|LLM|MODEL|ANTHROPIC|GEMINI|AI_)[A-Z_]*=" "$B/.env" | while IFS='=' read -r k v; do
  case "$k" in
    *KEY*|*TOKEN*|*SECRET*) if [ -n "$v" ]; then echo "  $k = <set, ${#v} chars>"; else echo "  $k = <empty>"; fi ;;
    *) echo "  $k = $v" ;;
  esac
done
echo "== python / packages in the CRM venv"; $B/venv/bin/python -V; $B/venv/bin/pip list 2>/dev/null | grep -iE "^(openai|httpx|requests|tiktoken|pydantic|flask|sqlalchemy) " 
echo "== other .env files with OPENAI"; grep -l "OPENAI" /home/sales.ivinfotech.com/aisales/.env /home/sales.ivinfotech.com/aisales/agent/.env 2>/dev/null
