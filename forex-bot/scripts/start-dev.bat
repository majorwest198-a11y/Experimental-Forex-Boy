@echo off
REM Development startup script for Forex Trading Bot (Windows)

echo 🚀 Starting Forex Trading Bot in development mode...

REM Check if .env exists
if not exist "config\.env" (
    echo ⚠️ config\.env not found. Creating from example...
    copy config\.env.example config\.env
    echo ❌ Please edit config\.env with your MT5 credentials before continuing
    pause
    exit /b 1
)

REM Load environment variables
for /f "tokens=* delims=" %%x in (config\.env) do (
    if not "%%x"=="" if not "%%x:~0,1%"=="#" set "%%x"
)

REM Check prerequisites
echo 🔍 Checking prerequisites...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found in PATH
    pause
    exit /b 1
)

where node >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js not found in PATH
    pause
    exit /b 1
)

echo ✓ Prerequisites OK

REM Start backend
echo 🔧 Starting backend...
cd backend
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate
pip install -q -r requirements.txt

REM Start backend in background
start "Forex Bot Backend" python main.py
echo Backend started in new window

cd ..

REM Wait for backend to be ready
echo ⏳ Waiting for backend to start...
for /l %%i in (1,1,30) do (
    curl -s http://localhost:8000/health >nul 2>&1
    if not errorlevel 1 (
        echo ✓ Backend ready
        goto backend_ready
    )
    timeout /t 1 /nobreak >nul
)
:backend_ready

REM Start frontend
echo 🎨 Starting frontend...
cd frontend
if not exist "node_modules" (
    echo Installing frontend dependencies...
    npm install
)
start "Forex Bot Frontend" npm run dev
echo Frontend started in new window

cd ..

echo ✅ Forex Trading Bot started!
echo.
echo 📊 Dashboard: http://localhost:3000
echo 🔌 API: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C in the backend/frontend windows to stop services
pause