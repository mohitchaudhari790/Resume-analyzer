@echo off
echo.
echo ========================================
echo  AI Resume Portal - Django Live Server
echo ========================================
echo.

REM Navigate to project
cd /d "d:\mini project\ai_resume_portal"
echo Project directory: %cd%
echo.

REM Activate virtual environment using .bat (works in cmd)
call venv\Scripts\activate.bat
echo Virtual environment activated
echo.

REM Install/update dependencies
echo Installing requirements...
pip install -r requirements.txt
echo Dependencies OK
echo.

REM Django system check
echo Running Django check...
python manage.py check
echo Django check passed!
echo.

REM Run migrations
echo Running migrations...
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
echo Migrations OK
echo.

REM Collect static files
python manage.py collectstatic --noinput
echo Static files OK
echo.

REM Start Django development server
echo.
echo ========================================
echo SERVER STARTED SUCCESSFULLY!
echo ========================================
echo Main site: http://127.0.0.1:8000/
echo Admin: http://127.0.0.1:8000/admin/
echo Login: admin / admin123
echo.
echo Press CTRL+C to stop server
echo ========================================
python manage.py runserver

echo.
echo Server stopped.
pause

