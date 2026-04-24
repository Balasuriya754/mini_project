# PowerShell script to start MCP Server and Open WebUI integration

Write-Host "🚀 Starting MCP Server and Open WebUI Integration..." -ForegroundColor Green

# Start the MCP server in the background
Write-Host "Starting MCP Server on port 5001..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "mcp_server.py" -NoNewWindow

# Wait a moment for the MCP server to start
Start-Sleep -Seconds 3

# Start Open WebUI using docker-compose
Write-Host "Starting Open WebUI on port 5000..." -ForegroundColor Yellow
docker-compose up -d

# Wait for Open WebUI to be ready
Write-Host "Waiting for Open WebUI to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Try to register tools automatically
Write-Host "Attempting to register tools with Open WebUI..." -ForegroundColor Yellow
python register_tools.py

# Display status
Write-Host "Services are running:" -ForegroundColor Cyan
Write-Host "- MCP Server: http://localhost:5001" -ForegroundColor Cyan
Write-Host "- Open WebUI: http://localhost:5000" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Cyan

Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# Keep the script running
try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
catch {
    Write-Host "`nShutting down services..." -ForegroundColor Red
    # Attempt to stop services
    docker-compose down
    Write-Host "Services stopped." -ForegroundColor Green
}