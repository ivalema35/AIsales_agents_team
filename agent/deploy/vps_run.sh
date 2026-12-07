#!/usr/bin/env bash
# VPS par kaam ka EK darwaza: repo ki deploy folder ka ek script server par root ke taur par chalata hai, aur zarurat ho to
# pehle kuch files /root/ me upload karta hai. Isi ek command par owner ek hi permission rule laga sakta hai
# (Bash(bash agent/deploy/vps_run.sh *)) taaki har baar alag command na dalni pade.
#
#   bash agent/deploy/vps_run.sh SCRIPT [FILE ...]
#     SCRIPT = agent/deploy/*.sh ya console/deploy/*.sh (sirf repo ke andar ki, commit hone wali scripts)
#     FILE   = repo ke andar ki file jo /root/ me jaayegi (secrets/.env/keys ki files mana hain)
#   VPS_DRY=1 ... = kuch chalaye bina dikhata hai ki kya hota
# Server aur key: VPS_SERVER (default root@<VPS_HOST>), VPS_KEY (default: is session ki claude_deploy key).
# Windows par OpenSSH ka ssh.exe use hota hai (Git ke ssh ko key ki permission par aapatti hoti hai).
set -euo pipefail

SERVER="${VPS_SERVER:-root@<VPS_HOST>}"
KEY="${VPS_KEY:-/c/Users/ADMINI~1/AppData/Local/Temp/claude/C--Users-Administrator-Desktop-wire-soldering/dec5451d-390d-44dc-a02c-fbc50c6d4a7c/scratchpad/sshkey/claude_deploy}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SSH="/c/Windows/System32/OpenSSH/ssh.exe"; [ -x "$SSH" ] || SSH="ssh"
SCP="/c/Windows/System32/OpenSSH/scp.exe"; [ -x "$SCP" ] || SCP="scp"
OPTS=(-i "$KEY" -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=accept-new)

die() { echo "vps_run: $*" >&2; exit 2; }
[ $# -ge 1 ] || die "usage: bash agent/deploy/vps_run.sh SCRIPT [FILE ...]"

# Path ko repo ke andar ka absolute path banao (.. se bahar nikalne wale raste mana)
inside_repo() {
  local p; p="$(cd "$REPO" && realpath -m -- "$1")"
  case "$p" in "$REPO"/*) echo "$p" ;; *) return 1 ;; esac
}

SCRIPT_ABS="$(inside_repo "$1")" || die "script repo ke andar honi chahiye: $1"
case "$SCRIPT_ABS" in "$REPO"/agent/deploy/*.sh|"$REPO"/console/deploy/*.sh) ;; *) die "script sirf agent/deploy/ ya console/deploy/ se chalti hai: $1" ;; esac
[ -f "$SCRIPT_ABS" ] || die "script nahi mili: $1"
shift

UPLOADS=()
for f in "$@"; do
  abs="$(inside_repo "$f")" || die "file repo ke andar honi chahiye: $f"
  [ -f "$abs" ] || die "file nahi mili: $f"
  base="$(basename "$abs")"
  case "$base" in .env|.env.*|*.env|*.pem|*.key|id_rsa*|id_ed25519*|claude_deploy*|*.db|*.sqlite*) die "secret/database file upload mana hai: $base" ;; esac
  UPLOADS+=("$abs")
done

if [ "${VPS_DRY:-0}" = "1" ]; then
  echo "DRY: server=$SERVER"
  for u in "${UPLOADS[@]+"${UPLOADS[@]}"}"; do echo "DRY: upload ${u#"$REPO"/} -> /root/$(basename "$u")"; done
  echo "DRY: run ${SCRIPT_ABS#"$REPO"/} as root over ssh"
  exit 0
fi

[ -f "$KEY" ] || die "ssh key nahi mili: $KEY"
if [ ${#UPLOADS[@]} -gt 0 ]; then
  "$SCP" "${OPTS[@]}" "${UPLOADS[@]}" "$SERVER:/root/"
fi
# Script stdin se jaati hai (CRLF hata kar) - ssh ki command line me kuch quote nahi jaata
tr -d '\r' < "$SCRIPT_ABS" | "$SSH" "${OPTS[@]}" "$SERVER" 'bash -s'
