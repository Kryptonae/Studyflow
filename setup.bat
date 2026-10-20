@echo off
setlocal
cd /d "%~dp0"
echo [1/4] Creating Python virtual environment...
py -3 -m venv .venv
if errorlevel 1 goto failed
echo [2/4] Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed
echo [3/4] Installing StudyFlow packages...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo [4/4] Installing Chromium for PDF export...
.venv\Scripts\python.exe -m playwright install chromium
if errorlevel 1 goto failed
echo.
echo Setup completed. Now double-click run.bat
pause
exit /b 0
:failed
echo.
echo Setup failed. Copy the error shown above and check your Python/internet connection.
pause
exit /b 1
