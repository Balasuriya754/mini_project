@echo off
echo 🚀 Starting MCP Server and Open WebUI Integration...

REM Start the MCP server in the background
echo Starting MCP Server on port 5001...
start /B python mcp_server.py
set MCP_PID=%ERRORLEVEL%

REM Wait a moment for the MCP server to start
timeout /t 3 /nobreak >nul

REM Start Open WebUI using docker-compose
echo Starting Open WebUI on port 5000...
docker-compose up -d

REM Wait for Open WebUI to be ready
echo Waiting for Open WebUI to be ready...
timeout /t 10 /nobreak >nul

REM Try to register tools automatically
echo Attempting to register tools with Open WebUI...
python register_tools.py

REM Keep the script running
echo Services are running:
echo - MCP Server: http://localhost:5001
echo - Open WebUI: http://localhost:5000
echo.
echo Press Ctrl+C to stop all services
echo.

REM Wait for termination signal (manual intervention required)
pause