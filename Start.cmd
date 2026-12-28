@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ENV=%LOCALAPPDATA%\EvelK\Subtitles-v1"
set "PY=%ENV%\Scripts\python.exe"
if exist "%ENV%\ready.txt" if exist "%PY%" goto run
echo First run downloads Python packages and GPU support. Allow 12 GB free.
if exist "%PY%" goto deps
py -3.11 -c "import tkinter,sys;assert sys.maxsize>2**32" >nul 2>&1
if errorlevel 1 goto local
py -3.11 -m venv "%ENV%" || goto fail
goto deps
:local
set "BASE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if exist "%BASE%" goto make
echo Python 3.11 is required. Install using Windows Package Manager?
choice /C YN
if errorlevel 2 goto fail
winget install -e --id Python.Python.3.11 --scope user --architecture x64 || goto fail
if not exist "%BASE%" goto fail
:make
"%BASE%" -m venv "%ENV%" || goto fail
:deps
"%PY%" -m pip install --upgrade pip || goto fail
"%PY%" -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128 || goto fail
"%PY%" -m pip install openai-whisper==20250625 imageio-ffmpeg==0.6.0 "numpy<2.3" || goto fail
"%PY%" -c "import tkinter,whisper,torch,imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())" || goto fail
echo ready>"%ENV%\ready.txt"
:run
"%PY%" -u subtitles.py %*
if errorlevel 1 goto fail
goto end
:fail
echo Setup or launch failed. See the message above and README.txt.
:end
popd
pause
