# Statistical Inference Copilot - PowerShell Startup Script
# Run as Administrator if needed for port binding

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Statistical Inference Copilot - Startup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Function to check if a command exists
function Test-Command($cmdname) {
    return [bool](Get-Command -Name $cmdname -ErrorAction SilentlyContinue)
}

# Check prerequisites
Write-Host "Checking prerequisites..." -ForegroundColor Yellow
if (-not (Test-Command python)) {
    Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

if (-not (Test-Command Rscript)) {
    Write-Host "❌ R not found. Please install R 4.0+" -ForegroundColor Red
    exit 1
}

if (-not (Test-Command ollama)) {
    Write-Host "❌ Ollama not found. Please install Ollama from https://ollama.ai" -ForegroundColor Red
    exit 1
}

Write-Host "✅ All prerequisites found" -ForegroundColor Green
Write-Host ""

# Start R Plumber Service
Write-Host "Starting R Plumber Service..." -ForegroundColor Yellow
Start-Process -FilePath "cmd" -ArgumentList "/k", "cd r_service && Rscript start_plumber.R" -WindowStyle Normal
Start-Sleep -Seconds 3

# Start Ollama Service
Write-Host "Starting Ollama Service..." -ForegroundColor Yellow
Start-Process -FilePath "cmd" -ArgumentList "/k", "ollama serve" -WindowStyle Normal
Start-Sleep -Seconds 3

# Start FastAPI Application
Write-Host "Starting FastAPI Application..." -ForegroundColor Yellow
Start-Process -FilePath "cmd" -ArgumentList "/k", "python main.py" -WindowStyle Normal
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "All services are starting..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "R Service: http://localhost:8001" -ForegroundColor White
Write-Host "Ollama: http://localhost:11434" -ForegroundColor White
Write-Host "FastAPI: http://localhost:8000" -ForegroundColor White
Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""

# Wait for user input
Write-Host "Press any key to open the API documentation..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Open browser
try {
    Start-Process "http://localhost:8000/docs"
} catch {
    Write-Host "Could not open browser automatically. Please visit: http://localhost:8000/docs" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Services are running in separate windows." -ForegroundColor Green
Write-Host "Close those windows to stop the services." -ForegroundColor Green
Write-Host ""
Write-Host "Press any key to exit this script..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
