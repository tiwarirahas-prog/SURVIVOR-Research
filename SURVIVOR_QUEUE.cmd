@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHONUTF8=1"
pushd "%~dp0" || exit /b 1
for %%P in ("%SURVIVOR_PYTHON%" "%LocalAppData%\Python\pythoncore-3.15-64\python.exe") do (
    if not "%%~P"=="" if exist "%%~P" (
        "%%~P" -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,10))" >nul 2>nul
        if not errorlevel 1 (
            set "survivor_exe=%%~P"
            goto run
        )
    )
)
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr /i /v /c:"\WindowsApps\"') do (
    "%%~P" -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,10))" >nul 2>nul
    if not errorlevel 1 (
        set "survivor_exe=%%~P"
        goto run
    )
)
echo A local Python 3.10 or later with SQLite is required.
echo If Python is installed, set SURVIVOR_PYTHON to the full path to python.exe.
set "survivor_status=1"
goto done

:run
"%survivor_exe%" -B research_queue.py %*
set "survivor_status=%errorlevel%"
goto done

:done
popd
if "%~1"=="" if not "%survivor_status%"=="0" pause
exit /b %survivor_status%
