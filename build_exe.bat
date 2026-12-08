@echo off
REM ─────────────────────────────────────────────────────────────
REM  build_exe.bat — builds ChatLink.exe from client.py
REM
REM  Run this from the repo root:   build_exe.bat
REM
REM  Before building, open client\config.py and set SERVER_IP
REM  to the server laptop's LAN IP (e.g. 192.168.1.10).
REM ─────────────────────────────────────────────────────────────

echo [ChatLink] Building ChatLink.exe ...

cd client

pyinstaller ^
  --onefile ^
  --windowed ^
  --name ChatLink ^
  --add-data "config.py;." ^
  --add-data "gui;gui" ^
  client.py

echo.
echo [ChatLink] Done.  Your executable is at:  client\dist\ChatLink.exe
echo Copy that file to any laptop on the same network and double-click it.
pause
