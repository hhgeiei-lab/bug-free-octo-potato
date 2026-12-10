@echo off
chcp 65001 >nul
echo [SetupDailyTask] Setting up Windows Task Scheduler for YouTube Auto Studio (ليالي الحكاية)...

set "ROOT=%~dp0"
if "%ROOT%"=="" set "ROOT=%CD%\"

REM Remove trailing backslash if present
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

for /f "delims=" %%i in ('where python') do set "PYTHON_EXE=%%i"
if "%PYTHON_EXE%"=="" set "PYTHON_EXE=python"

echo [SetupDailyTask] Python path: %PYTHON_EXE%
echo [SetupDailyTask] Project root: %ROOT%

schtasks /create /tn "YouTubeAutoStudioDaily" /tr "\"%PYTHON_EXE%\" \"%ROOT%\src\daily_runner.py\"" /sc daily /st 09:00 /f
if %errorlevel% equ 0 (
    echo [SetupDailyTask] Successfully registered Windows Task 'YouTubeAutoStudioDaily' to run daily at 09:00 AM!
) else (
    echo [SetupDailyTask] Note: schtasks creation requires Administrator privileges if creating system-wide tasks.
    echo [SetupDailyTask] You can also run setup-daily-task.bat as Administrator or use PowerShell scripts/install-daily-task.ps1.
)
pause
