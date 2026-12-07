# ONE command that sets up the Telegram sales agent on the VPS from this PC:
#   1) uploads the code package + setup script   2) runs the setup on the server (user, sandbox, systemd unit)
#   3) asks you, in hidden prompts, for the three settings (they never go through any chat)   4) starts the service and shows its state.
# Before you run it have ready: the Telegram bot token (from @BotFather), your numeric Telegram id (from @userinfobot), and the token that
# `claude setup-token` prints on this PC.
#   powershell -NoProfile -ExecutionPolicy Bypass -File agent\deploy\vps_agent_install.ps1
param(
    [int]$From = 1,          # 3 = skip the upload and the setup (already done), start at the three hidden prompts
    [string]$Key ="C:\Users\ADMINI~1\AppData\Local\Temp\claude\C--Users-Administrator-Desktop-wire-soldering\dec5451d-390d-44dc-a02c-fbc50c6d4a7c\scratchpad\sshkey\claude_deploy",
    [string]$Server = "root@<VPS_HOST>"
)
$ErrorActionPreference = "Stop"
$deploy = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $deploy "..\..")).Path
$pkg = Join-Path $repo "agent\state\agent_code_vps.tgz"
$setup = Join-Path $deploy "setup_vps_agent.sh"
if (-not (Test-Path $pkg)) { throw "package not found: $pkg (ask Claude to rebuild it)" }

function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE) - copy the lines above and show them to Claude" } }

if ($From -le 1) {
    Step "1/4 uploading the code package and the setup script"
    scp -i $Key $pkg $setup "${Server}:/root/"
    Check "upload"
}
if ($From -le 2) {
    Step "2/4 setup on the server (creates the user, the sandbox and the service; does not start it yet)"
    ssh -i $Key $Server 'sed -i "s/\r$//" /root/setup_vps_agent.sh; PKG=/root/agent_code_vps.tgz bash /root/setup_vps_agent.sh'
    Check "setup"
}

Step "3/4 your three settings (hidden prompts)"
foreach ($n in @("TELEGRAM_BOT_TOKEN", "TELEGRAM_OWNER_ID", "CLAUDE_CODE_OAUTH_TOKEN")) {
    & (Join-Path $deploy "set_vps_secret.ps1") -Name $n -Key $Key -Server $Server
    Check "saving $n"
}

Step "4/4 starting the agent"
ssh -i $Key $Server "bash /root/setup_vps_agent.sh --start"
Check "start"
Write-Host ""
Write-Host "Done. Now send /start to your bot on Telegram and tell Claude what you see." -ForegroundColor Green
