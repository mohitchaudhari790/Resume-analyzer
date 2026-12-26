@echo off
echo Fixing Django Server...
echo ========================================
echo Step 1: Navigate to project
cd /d "d:\mini project\ai_resume_portal"
echo.

echo Step 2: Activate virtual environment
call venv\Scripts\activate.bat || call venv\Scripts\activate
echo.

echo Step 3: Install missing dependencies
pip install -r requirements.txt
echo.

echo Step 4: Test ai_utils import
python -c "import portal.ai_utils; print('ai_utils OK!')"
echo.

echo Step 5: Run Django check
python manage.py check
echo.

echo Step 6: Make and apply migrations
python manage.py makemigrations
python manage.py migrate
echo.

echo Step 7: Populate sample jobs
python manage.py populate_jobs
echo.

echo Step 8: Start server
echo.
echo ========================================
echo Server starting at http://127.0.0.1:8000/
echo Press Ctrl+C to stop
echo ========================================
python manage.py runserver

echo Fixed! Server running. Press Ctrl+C to stop.

