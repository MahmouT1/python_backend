# ⚡ Quick Start Guide

## 🎯 3 Simple Steps

### 1️⃣ Setup Environment & Install Dependencies

**PowerShell:**
```powershell
.\setup.ps1
```

**Command Prompt:**
```batch
.\setup.bat
```

### 2️⃣ Configure Environment Variables

Edit `.env` file and add your OpenAI API key:
```env
OPENAI_API_KEY=sk-your-actual-key-here
```

### 3️⃣ Run Backend

**PowerShell:**
```powershell
.\run.ps1
```

**Command Prompt:**
```batch
.\run.bat
```

That's it! 🎉 The backend will start on `http://localhost:8000`

---

## 📚 Need More Details?

- Arabic Guide: See `SETUP_AR.md`
- Full Documentation: See `README.md`

---

## ⚠️ Troubleshooting

**Problem:** PowerShell execution policy error
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Problem:** Python not found
- Install Python 3.8+ from https://www.python.org/
- Make sure to check "Add Python to PATH" during installation

**Problem:** Missing .env file
- Copy `.env.example` to `.env`
- Add your `OPENAI_API_KEY`

