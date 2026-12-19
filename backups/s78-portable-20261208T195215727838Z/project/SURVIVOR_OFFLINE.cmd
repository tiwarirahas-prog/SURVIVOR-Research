@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHONUTF8=1"
pushd "%~dp0" || exit /b 1
if defined SURVIVOR_PYTHON (
    call :probe "%SURVIVOR_PYTHON%"
    if not errorlevel 1 goto run
)
if exist "%LocalAppData%\Python\pythoncore-3.15-64\python.exe" (
    call :probe "%LocalAppData%\Python\pythoncore-3.15-64\python.exe"
    if not errorlevel 1 goto run
)
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr /i /v /c:"\WindowsApps\"') do (
    call :probe "%%P"
    if not errorlevel 1 goto run
)
where.exe py.exe >nul 2>nul
if not errorlevel 1 (
    py -3 -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,10))" >nul 2>nul
    if not errorlevel 1 goto launch_py
)
echo A local Python 3.10 or later with SQLite is required.
echo If Python is installed, set SURVIVOR_PYTHON to the full path to python.exe.
set "survivor_status=1"
goto done

:probe
if not exist "%~1" exit /b 1
"%~1" -I -B -c "import sys, sqlite3; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 exit /b 1
set "survivor_exe=%~1"
exit /b 0

:run
"%survivor_exe%" -B offline_app.py %*
set "survivor_status=%errorlevel%"
goto done

:launch_py
py -3 -B offline_app.py %*
set "survivor_status=%errorlevel%"

:done
popd
if "%~1"=="" if not "%survivor_status%"=="0" pause
exit /b %survivor_status%
