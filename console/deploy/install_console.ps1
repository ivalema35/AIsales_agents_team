# ONE command: installs the Agent Console on the VPS and (unless -SkipCutover) switches https://sales.ivinfotech.com to it.
#   1) uploads the package + scripts   2) installs it on the server (own user, own venv, service on 127.0.0.1:5010; the live site is untouched)
#   3) asks for YOUR dashboard password in a hidden prompt (it never goes through any chat)   4) starts it
#   5) cutover: the sales site now shows the new console; the old screens and the old automation stop (reversible: console_cutover.sh --rollback)
#   powershell -NoProfile -ExecutionPolicy Bypass -File console\deploy\install_console.ps1
# Re-run it any time to update the console code: the password and the data stay. Use -SkipCutover to install without switching the site yet.
param(
    [int]$From = 1,          # 3 = skip the upload and the install (already done) and start at the password prompt
    [switch]$Update,         # new console code only: upload, install, restart. No password prompt, no cutover (password, data and the live switch stay as they are)
    [switch]$SkipCutover,
    [string]$Key = "C:\Users\ADMINI~1\AppData\Local\Temp\claude\C--Users-Administrator-Desktop-wire-soldering\dec5451d-390d-44dc-a02c-fbc50c6d4a7c\scratchpad\sshkey\claude_deploy",
    [string]$Server = "root@<VPS_HOST>"
)
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here "..\..")).Path
$pkg = Join-Path $repo "agent\state\console_pkg.tgz"
if (-not (Test-Path $pkg)) { throw "package not found: $pkg (ask Claude to rebuild it)" }
function Step($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE) - copy the lines above and show them to Claude" } }

if ($From -le 1) {
    Step "1/5 uploading"
    scp -i $Key $pkg (Join-Path $here "deploy_console.sh") (Join-Path $here "console_cutover.sh") "${Server}:/root/"
    Check "upload"
}
if ($From -le 2) {
    Step "2/5 installing on the server (the live site is not touched)"
    ssh -i $Key $Server 'bash /root/deploy_console.sh'
    Check "install"
}

if ($Update) {
    Step "restarting the console with the new code"
    ssh -i $Key $Server 'bash /root/deploy_console.sh --start'
    Check "restart"
    Write-Host ""; Write-Host "Updated. Reload https://sales.ivinfotech.com (Ctrl+F5 once so the browser takes the new design)." -ForegroundColor Green
    exit 0
}

Step "3/5 your dashboard password (hidden prompt; at least 10 characters; you will type it on the login page)"
& (Join-Path $repo "agent\deploy\set_vps_secret.ps1") -Name CONSOLE_PASSWORD -Key $Key -Server $Server
Check "saving the password"

Step "4/5 starting the console"
ssh -i $Key $Server 'bash /root/deploy_console.sh --start'
Check "start"

if ($SkipCutover) { Write-Host ""; Write-Host "Installed, not switched. Switch later with: ssh ... bash /root/console_cutover.sh" -ForegroundColor Yellow; exit 0 }
Step "5/5 switching sales.ivinfotech.com to the console (rolls back by itself if the check fails)"
ssh -i $Key $Server 'bash /root/console_cutover.sh'
Check "cutover"
Write-Host ""
Write-Host "Done. Open https://sales.ivinfotech.com and sign in with your password." -ForegroundColor Green
