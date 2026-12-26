@echo off
title AI Resume Portal - Django Server
color 0A

echo ========================================
echo     AI Resume Portal - Starting Server
echo ========================================
echo.

echo [1/4] Navigating to project directory...
cd /d "d:\mini project\ai_resume_portal"
if errorlevel 1 (
    echo ERROR: Could not navigate to project directory
    pause
    exit /b 1
)

echo [2/4] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo [3/4] Installing dependencies (if needed)...
pip install -r requirements.txt --quiet

echo [4/4] Starting Django development server...
echo.
echo ========================================
echo SERVER READY!
echo URL: http://127.0.0.1:8000/
echo Admin: http://127.0.0.1:8000/admin/
echo Login: admin / admin123
echo ========================================
echo.
python manage.py runserver

echo.
echo Server stopped. Press any key to close...
pause >nul

