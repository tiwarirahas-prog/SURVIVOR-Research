@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHONUTF8=1"
pushd "%~dp0" || exit /b 1
for %%P in ("%SURVIVOR_PYTHON%" "%LocalAppData%\Python\pythoncore-3.15-64\python.exe") do (
    if not "%%~P"=="" if exist "%%~P" (
        "%%~P" -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,11))" >nul 2>nul
        if not errorlevel 1 (
            set "survivor_exe=%%~P"
            goto launch
        )
    )
)
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr /i /v /c:"\WindowsApps\"') do (
    "%%~P" -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,11))" >nul 2>nul
    if not errorlevel 1 (
        set "survivor_exe=%%~P"
        goto launch
    )
)
echo Local Python 3.11 or newer with SQLite is required.
echo You can point SURVIVOR_PYTHON at your existing python.exe.
set "result=1"
goto done

:launch
if "%~1"=="" goto menu
"%survivor_exe%" -B market_observation.py %*
set "result=%errorlevel%"
goto done

:menu
echo.
echo SURVIVOR Observation Only
echo 1 Start a three-minute public market observation
echo 2 Inspect saved observations without internet
echo Q Quit
choice /c 12Q /n /m "Choose 1, 2, or Q: "
if errorlevel 3 goto quit
if errorlevel 2 goto inspect
echo Press Ctrl+C to stop observation early.
"%survivor_exe%" -B market_observation.py observe --seconds 180
goto menu

:inspect
"%survivor_exe%" -B market_observation.py status
goto menu

:quit
set "result=0"

:done
popd
if "%~1"=="" if not "%result%"=="0" pause
exit /b %result%
