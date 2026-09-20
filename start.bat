@echo off
echo ========================================
echo Statistical Inference Copilot - Startup
echo ========================================
echo.

echo Starting R Plumber Service...
start "R Service" cmd /k "cd r_service && Rscript start_plumber.R"
timeout /t 3 /nobreak >nul

echo Starting Ollama Service...
start "Ollama" cmd /k "ollama serve"
timeout /t 3 /nobreak >nul

echo Starting FastAPI Application...
start "FastAPI" cmd /k "python main.py"
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo All services are starting...
echo ========================================
echo.
echo R Service: http://localhost:8001
echo Ollama: http://localhost:11434
echo FastAPI: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press any key to open the API documentation...
pause >nul
start http://localhost:8000/docs
