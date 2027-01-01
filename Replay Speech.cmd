@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PY=%LOCALAPPDATA%\EvelK\Subtitles-v11\Scripts\python.exe"
if not exist "%PY%" (
  echo Please run Start.cmd once to prepare SubForge.
  pause
  exit /b 1
)
"%PY%" -X utf8 replay_speech.py %*
set "RESULT=%ERRORLEVEL%"
popd
pause
exit /b %RESULT%
