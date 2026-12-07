@echo off
REM Starts the Claude Code "operator" session with the Telegram channel (research preview). Keep this window OPEN.
REM - Uses your Claude subscription login. NEVER set ANTHROPIC_API_KEY on this PC (it would silently switch to pay-per-token billing).
REM - Run it from anywhere: it moves to the repo root first so CLAUDE.md, .claude/agents and agent/memory.md are loaded.
set ANTHROPIC_API_KEY=
set ANTHROPIC_AUTH_TOKEN=
cd /d "%~dp0\.."
title Ivinfotech sales operator (Claude Code)
claude --channels plugin:telegram@claude-plugins-official
echo.
echo The operator session ended. Press any key to close.
pause >nul
