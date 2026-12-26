@echo off
cls
echo ========================================
echo   AI Resume Portal - Complete Setup
echo ========================================
echo.

cd /d "d:\mini project"

echo [1/4] Installing dependencies...
venv\Scripts\pip.exe install -q -r ai_resume_portal\requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies!
    pause
    exit /b 1
)
echo [OK] Dependencies installed
echo.

echo [2/4] Downloading spaCy model...
venv\Scripts\python.exe -m spacy download en_core_web_sm
echo [OK] spaCy model ready
echo.

echo [3/4] Setting up database...
cd ai_resume_portal
..\venv\Scripts\python.exe manage.py migrate --noinput
..\venv\Scripts\python.exe create_test_user.py
echo [OK] Database ready
echo.

echo [4/4] Starting server...
echo.
echo ========================================
echo   Server Starting...
echo ========================================
echo.
echo   URL: http://127.0.0.1:8000
echo   Login: http://127.0.0.1:8000/login/
echo.
echo   Username: testuser
echo   Password: testpass123
echo.
echo   Press CTRL+C to stop
echo ========================================
echo.

..\venv\Scripts\python.exe manage.py runserver

pause
