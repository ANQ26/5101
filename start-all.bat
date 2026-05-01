@echo off
echo Starting Enterprise AI Knowledge Base System...

echo.
echo ========================================
echo Starting Python RAG Service...
echo ========================================
start "Python RAG Service" cmd /c "%~dp0start-python.bat"

echo Waiting for Python service to start...
timeout /t 5 /nobreak > nul

echo.
echo ========================================
echo Starting Java Backend Service...
echo ========================================
start "Java Backend Service" cmd /c "%~dp0start-java.bat"

echo.
echo ========================================
echo System starting...
echo ========================================
echo.
echo Python Service: http://localhost:5000
echo Java Service:   http://localhost:8080
echo.
echo Press any key to stop all services...
pause > nul

echo Stopping all services...
taskkill /FI "WINDOWTITLE eq Python RAG Service*" /F
taskkill /FI "WINDOWTITLE eq Java Backend Service*" /F

echo All services stopped.
pause
