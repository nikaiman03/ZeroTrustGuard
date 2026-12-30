@echo off
cd /d C:\IoT\monitoring\dashboard
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8090 " ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1
start "" /B "C:\IoT\node-v24.24.0-win-x64\node.exe" server.js > server.log 2> server.err.log
echo Dashboard started: http://127.0.0.1:8090
