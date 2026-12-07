# Puts ONE setting (a token, a key, an id) into the agent's env file on the VPS, WITHOUT the value ever appearing in a chat, in a
# command line, on the screen or in a log: you type it into a hidden prompt, it travels to the server on the ssh input stream.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File agent\deploy\set_vps_secret.ps1 -Name TELEGRAM_BOT_TOKEN
#   ... -Name TELEGRAM_OWNER_ID          (the numeric id from @userinfobot)
#   ... -Name CLAUDE_CODE_OAUTH_TOKEN    (the token printed by `claude setup-token` on this PC)
#   ... -Name APIFY_TOKEN                (later)
# CLAUDE_CODE_OAUTH_TOKEN goes to /home/salesagent/claude.env, everything else to <aisales>/agent/.env (mode 600, owner salesagent).
# Run it again with the same -Name to replace a value. Needs the setup script to have run once (it creates the two files).
param(
    [Parameter(Mandatory = $true)][string]$Name,
    [string]$Key = "C:\Users\ADMINI~1\AppData\Local\Temp\claude\C--Users-Administrator-Desktop-wire-soldering\dec5451d-390d-44dc-a02c-fbc50c6d4a7c\scratchpad\sshkey\claude_deploy",
    [string]$Server = "root@<VPS_HOST>"
)
$ErrorActionPreference = "Stop"
if ($Name -notmatch '^[A-Z][A-Z0-9_]{2,40}$') { throw "the name must look like TELEGRAM_BOT_TOKEN (capital letters, digits, underscore)" }
# where each kind of setting lives on the server, and who must own that file
if ($Name -eq "CLAUDE_CODE_OAUTH_TOKEN") { $file = "/home/salesagent/claude.env"; $owner = "salesagent" }
elseif ($Name -like "CONSOLE_*") { $file = "/opt/agent-console/.env"; $owner = "console" }          # the owner dashboard (CONSOLE_PASSWORD)
else { $file = "/home/sales.ivinfotech.com/aisales/agent/.env"; $owner = "salesagent" }

$secure = Read-Host -Prompt "Value for $Name (typing is hidden)" -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
if ([string]::IsNullOrWhiteSpace($plain) -or $plain -match '\s') { throw "the value is empty or contains spaces - nothing was sent" }
if ($Name -eq "CONSOLE_RESEND_WEBHOOK_SECRET" -and $plain -notmatch '^whsec_[A-Za-z0-9+/=]{30,}$') { throw "that is not a Resend signing secret (it must start with whsec_ and have no spaces; you pasted $($plain.Length) characters that start with '$($plain.Substring(0, [Math]::Min(6, $plain.Length)))') - nothing was sent. Put the real secret in the clipboard again (python agent\tools\resend_webhook.py secret) and paste it with Ctrl+V without copying anything else in between" }
if ($Name -eq "CONSOLE_PASSWORD" -and $plain.Length -lt 10) { throw "the dashboard password must have at least 10 characters (you typed $($plain.Length)) - nothing was sent, run it again with a longer one" }

# Nothing special goes on the ssh command line (Windows PowerShell 5.1 strips double quotes from native command arguments, which broke the
# first version). The whole remote script travels on ssh's input stream; the value inside it is base64, so no character in it can matter.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($plain))
$tpl = @'
set -e
f='__FILE__'
test -f "$f" || { echo "missing $f - run setup_vps_agent.sh first"; exit 1; }
v=$(printf %s '__B64__' | base64 -d)
sed -i '/^__NAME__=/d' "$f"
printf '%s=%s\n' '__NAME__' "$v" >> "$f"
chown __OWNER__:__OWNER__ "$f"; chmod 600 "$f"
echo "saved __NAME__ in $f (value not shown)"
'@
$script = ($tpl.Replace('__FILE__', $file).Replace('__B64__', $b64).Replace('__NAME__', $Name).Replace('__OWNER__', $owner) -replace "`r`n", "`n")
$script | ssh -i $Key $Server bash -s
if ($LASTEXITCODE -ne 0) { throw "saving $Name failed (exit code $LASTEXITCODE)" }
$plain = $null; $b64 = $null; $script = $null
