@echo off
setlocal
chcp 65001 >nul
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUTF8=1
set PYTHONPATH=
set PYTHONHOME=
set PYTHONOPTIMIZE=
if defined OB_PYTHON (
  "%OB_PYTHON%" -s -B -u "%~dp0app\run.py" %*
  goto done
)
py -3.12 -B -c "import sqlite3" >nul 2>&1
if not errorlevel 1 (
  py -3.12 -s -B -u "%~dp0app\run.py" %*
  goto done
)
py -3 -B -c "import sys,sqlite3;sys.exit(sys.version_info[:2]<(3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -s -B -u "%~dp0app\run.py" %*
  goto done
)
python -B -c "import sys,sqlite3;sys.exit(sys.version_info[:2]<(3,10))" >nul 2>&1
if errorlevel 1 (
  echo Please install Python 3.12 and restart this launcher.
  pause
  exit /b 1
)
python -s -B -u "%~dp0app\run.py" %*
:done
set RESULT=%ERRORLEVEL%
if not "%RESULT%"=="0" pause
exit /b %RESULT%
