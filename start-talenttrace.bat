@echo off
setlocal
title TalentTrace Development Environment

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\orchestrator.ps1" %*
exit /b %errorlevel%
