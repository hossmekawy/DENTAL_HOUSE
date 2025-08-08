@echo off
ECHO "Starting Django server for production..."
SET DJANGO_SETTINGS_MODULE=dental_house_store.settings
SET PYTHONUNBUFFERED=1
start "" http://127.0.0.1:8000
venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000 
PAUSE