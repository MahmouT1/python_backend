# ============================================================================
# Doubly AI Chatbot - Setup Script (PowerShell)
# ============================================================================
# هذا السكربت يقوم بإنشاء البيئة الافتراضية وتثبيت جميع المتطلبات
# ============================================================================

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   🚀 Doubly AI Chatbot - Setup Script" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# التحقق من وجود Python
Write-Host "📋 Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "   ✓ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "   ✗ Python is not installed or not in PATH!" -ForegroundColor Red
    Write-Host "   Please install Python 3.8+ from https://www.python.org/" -ForegroundColor Red
    exit 1
}

# التحقق من إصدار Python
$versionMatch = $pythonVersion -match "Python (\d+)\.(\d+)"
if ($versionMatch) {
    $majorVersion = [int]$matches[1]
    $minorVersion = [int]$matches[2]
    if ($majorVersion -lt 3 -or ($majorVersion -eq 3 -and $minorVersion -lt 8)) {
        Write-Host "   ✗ Python 3.8+ is required! Found: $pythonVersion" -ForegroundColor Red
        exit 1
    }
}

# التحقق من وجود pip
Write-Host "📦 Checking pip installation..." -ForegroundColor Yellow
try {
    $pipVersion = python -m pip --version 2>&1
    Write-Host "   ✓ Found: $pipVersion" -ForegroundColor Green
} catch {
    Write-Host "   ✗ pip is not available!" -ForegroundColor Red
    exit 1
}

# تحديد مسار البيئة الافتراضية
$venvPath = Join-Path $PSScriptRoot "venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$venvPip = Join-Path $venvPath "Scripts\pip.exe"

# التحقق من وجود البيئة الافتراضية
if (Test-Path $venvPath) {
    Write-Host ""
    Write-Host "⚠️  Virtual environment already exists at: $venvPath" -ForegroundColor Yellow
    $response = Read-Host "   Do you want to recreate it? (y/N)"
    if ($response -eq "y" -or $response -eq "Y") {
        Write-Host "   Removing existing virtual environment..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $venvPath
        Write-Host "   ✓ Removed" -ForegroundColor Green
    } else {
        Write-Host "   Using existing virtual environment..." -ForegroundColor Green
    }
}

# إنشاء البيئة الافتراضية إذا لم تكن موجودة
if (-not (Test-Path $venvPath)) {
    Write-Host ""
    Write-Host "🔨 Creating virtual environment..." -ForegroundColor Yellow
    python -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "   ✗ Failed to create virtual environment!" -ForegroundColor Red
        exit 1
    }
    Write-Host "   ✓ Virtual environment created at: $venvPath" -ForegroundColor Green
}

# التحقق من وجود pip في البيئة الافتراضية
if (-not (Test-Path $venvPip)) {
    Write-Host "   ✗ pip not found in virtual environment!" -ForegroundColor Red
    exit 1
}

# ترقية pip
Write-Host ""
Write-Host "⬆️  Upgrading pip..." -ForegroundColor Yellow
& $venvPython -m pip install --upgrade pip --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "   ✗ Failed to upgrade pip!" -ForegroundColor Red
    exit 1
}
Write-Host "   ✓ pip upgraded successfully" -ForegroundColor Green

# تثبيت المتطلبات
Write-Host ""
Write-Host "📥 Installing requirements from requirements.txt..." -ForegroundColor Yellow
if (-not (Test-Path "requirements.txt")) {
    Write-Host "   ✗ requirements.txt not found!" -ForegroundColor Red
    exit 1
}

& $venvPip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "   ✗ Failed to install requirements!" -ForegroundColor Red
    exit 1
}
Write-Host "   ✓ All requirements installed successfully" -ForegroundColor Green

# التحقق من ملف .env
Write-Host ""
Write-Host "🔐 Checking .env file..." -ForegroundColor Yellow
$envPath = Join-Path $PSScriptRoot ".env"
$envExamplePath = Join-Path $PSScriptRoot ".env.example"

if (-not (Test-Path $envPath)) {
    if (Test-Path $envExamplePath) {
        Write-Host "   ⚠️  .env file not found. Copying from .env.example..." -ForegroundColor Yellow
        Copy-Item $envExamplePath $envPath
        Write-Host "   ✓ Created .env file from template" -ForegroundColor Green
        Write-Host "   ⚠️  Please edit .env and add your OPENAI_API_KEY!" -ForegroundColor Yellow
    } else {
        Write-Host "   ⚠️  .env file not found. You may need to create it manually." -ForegroundColor Yellow
    }
} else {
    Write-Host "   ✓ .env file exists" -ForegroundColor Green
}

# عرض ملخص
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "   ✅ Setup completed successfully!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Cyan
Write-Host "   1. Edit .env file and add your OPENAI_API_KEY" -ForegroundColor White
Write-Host "   2. Run the backend using:" -ForegroundColor White
Write-Host "      .\run.ps1" -ForegroundColor Yellow
Write-Host "      OR" -ForegroundColor White
Write-Host "      .\run.bat" -ForegroundColor Yellow
Write-Host ""
Write-Host "📚 To activate the virtual environment manually:" -ForegroundColor Cyan
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host ""

