@echo off
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
if exist "python\python.exe" goto run
if exist "python" (
  echo Incomplete python folder. Rename it and retry.
  goto fail
)
set "ARCHIVE=python-3.13.9-embed-amd64.zip"
set "TEMP_DIR=python.tmp"
if not exist "%ARCHIVE%" (
  echo First launch: downloading portable Python from python.org...
  curl.exe --fail --location --retry 2 --output "%ARCHIVE%.part" "https://www.python.org/ftp/python/3.13.9/python-3.13.9-embed-amd64.zip"
  if errorlevel 1 goto fail
  move /y "%ARCHIVE%.part" "%ARCHIVE%" >nul
  if errorlevel 1 goto fail
)
if exist "%TEMP_DIR%" (
  echo Incomplete python.tmp folder. Rename it and retry.
  goto fail
)
mkdir "%TEMP_DIR%"
if errorlevel 1 goto fail
tar.exe -xf "%ARCHIVE%" -C "%TEMP_DIR%"
if errorlevel 1 goto fail
if not exist "%TEMP_DIR%\python313._pth" goto fail
if not exist "%TEMP_DIR%\python.exe" goto fail
>>"%TEMP_DIR%\python313._pth" echo.
>>"%TEMP_DIR%\python313._pth" echo ..
"%TEMP_DIR%\python.exe" -c "import sqlite3, ssl, http.server, getpass, webbrowser; print(sqlite3.sqlite_version)"
if errorlevel 1 goto fail
move "%TEMP_DIR%" "python" >nul
if errorlevel 1 goto fail
:run
"%~dp0python\python.exe" "%~dp0aktualizator.py"
if errorlevel 1 goto fail
"%~dp0python\python.exe" "%~dp0serwer.py"
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. See Instrukcja_Portable.txt.
pause
exit /b 1
