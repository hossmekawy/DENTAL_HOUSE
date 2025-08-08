@echo off
TITLE Django Project Installer

:: --- 1. Check for Python ---
ECHO Checking for Python installation...
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    ECHO Python not found! Please complete the installation from the installer.
    START "" "installer\python-3.10.8-amd64.exe"
    GOTO :eof
)
ECHO Python is installed.
ECHO.

:: --- 2. Check for Virtual Environment ---
ECHO Checking for virtual environment ('venv')...
IF NOT EXIST venv\ (
    ECHO Virtual environment not found. Creating one now...
    python -m venv venv
    ECHO Virtual environment created successfully.
) ELSE (
    ECHO Virtual environment already exists. Skipping creation.
)
ECHO.

:: --- 3. Activate and Install Requirements ---
ECHO Activating virtual environment and installing requirements...
CALL venv\Scripts\activate.bat
pip install -r requirements.txt
ECHO.

ECHO =================================
ECHO  Installation process complete!
ECHO =================================
PAUSE