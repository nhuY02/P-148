@echo off
REM Cross-platform Python launcher for AI log hooks (Windows cmd.exe).
REM Tries py -3 -> python -> python3 on PATH, then the project venv and
REM common per-user Python installations when Codex starts with a reduced PATH.
REM Exits 0 silently if no Python is found - hooks must never block the AI tool.

where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3 %*
  if not errorlevel 1 exit /b 0
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
  python %*
  if not errorlevel 1 exit /b 0
)

where python3 >nul 2>nul
if %ERRORLEVEL%==0 (
  python3 %*
  if not errorlevel 1 exit /b 0
)

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" %*
  if not errorlevel 1 exit /b 0
)

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do if exist "%%~fD\python.exe" (
  set "AI_LOG_PYTHON=%%~fD\python.exe"
  goto run_user_python
)

exit /b 0

:run_user_python
"%AI_LOG_PYTHON%" %*
exit /b %ERRORLEVEL%
