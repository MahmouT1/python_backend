@echo off
REM ============================================================================
REM Doubly AI Chatbot - Setup Script (Batch)
REM ============================================================================
REM هذا السكربت يقوم بإنشاء البيئة الافتراضية وتثبيت جميع المتطلبات
REM ============================================================================

echo.
echo ============================================================
echo    🚀 Doubly AI Chatbot - Setup Script
echo ============================================================
echo.

REM التحقق من وجود Python
echo 📋 Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo    ✗ Python is not installed or not in PATH!
    echo    Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)
python --version

REM التحقق من وجود pip
echo.
echo 📦 Checking pip installation...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo    ✗ pip is not available!
    pause
    exit /b 1
)
python -m pip --version

REM تحديد مسار البيئة الافتراضية
set VENV_PATH=%~dp0venv
set VENV_PYTHON=%VENV_PATH%\Scripts\python.exe
set VENV_PIP=%VENV_PATH%\Scripts\pip.exe

REM التحقق من وجود البيئة الافتراضية
if exist "%VENV_PATH%" (
    echo.
    echo ⚠️  Virtual environment already exists!
    set /p RECREATE="   Do you want to recreate it? (y/N): "
    if /i "%RECREATE%"=="y" (
        echo    Removing existing virtual environment...
        rmdir /s /q "%VENV_PATH%"
        echo    ✓ Removed
    ) else (
        echo    Using existing virtual environment...
    )
)

REM إنشاء البيئة الافتراضية إذا لم تكن موجودة
if not exist "%VENV_PATH%" (
    echo.
    echo 🔨 Creating virtual environment...
    python -m venv "%VENV_PATH%"
    if errorlevel 1 (
        echo    ✗ Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo    ✓ Virtual environment created
)

REM التحقق من وجود pip في البيئة الافتراضية
if not exist "%VENV_PIP%" (
    echo    ✗ pip not found in virtual environment!
    pause
    exit /b 1
)

REM ترقية pip
echo.
echo ⬆️  Upgrading pip...
"%VENV_PYTHON%" -m pip install --upgrade pip --quiet
if errorlevel 1 (
    echo    ✗ Failed to upgrade pip!
    pause
    exit /b 1
)
echo    ✓ pip upgraded successfully

REM تثبيت المتطلبات
echo.
echo 📥 Installing requirements from requirements.txt...
if not exist "requirements.txt" (
    echo    ✗ requirements.txt not found!
    pause
    exit /b 1
)

"%VENV_PIP%" install -r requirements.txt
if errorlevel 1 (
    echo    ✗ Failed to install requirements!
    pause
    exit /b 1
)
echo    ✓ All requirements installed successfully

REM التحقق من ملف .env
echo.
echo 🔐 Checking .env file...
set ENV_PATH=%~dp0.env
set ENV_EXAMPLE_PATH=%~dp0.env.example

if not exist "%ENV_PATH%" (
    if exist "%ENV_EXAMPLE_PATH%" (
        echo    ⚠️  .env file not found. Copying from .env.example...
        copy "%ENV_EXAMPLE_PATH%" "%ENV_PATH%" >nul
        echo    ✓ Created .env file from template
        echo    ⚠️  Please edit .env and add your OPENAI_API_KEY!
    ) else (
        echo    ⚠️  .env file not found. You may need to create it manually.
    )
) else (
    echo    ✓ .env file exists
)

REM عرض ملخص
echo.
echo ============================================================
echo    ✅ Setup completed successfully!
echo ============================================================
echo.
echo 📝 Next steps:
echo    1. Edit .env file and add your OPENAI_API_KEY
echo    2. Run the backend using:
echo       .\run.bat
echo.
echo 📚 To activate the virtual environment manually:
echo    %VENV_PATH%\Scripts\activate.bat
echo.

pause

