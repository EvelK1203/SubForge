@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ENV=%LOCALAPPDATA%\EvelK\Subtitles-v11"
set "PY=%ENV%\Scripts\python.exe"
set "CUDA_LIB=%LOCALAPPDATA%\EvelK\Subtitles-v1\Lib\site-packages\torch\lib"
if not exist "%CUDA_LIB%\cublas64_12.dll" set "CUDA_LIB=%ENV%\Lib\site-packages\torch\lib"
set "PATH=%CUDA_LIB%;%PATH%"
if exist "%ENV%\ready.txt" if exist "%PY%" goto run
echo First run downloads Python packages and GPU support. Allow 12 GB free.
if exist "%PY%" goto deps
if exist "%LOCALAPPDATA%\EvelK\Subtitles-v1\Scripts\python.exe" goto upgrade
py -3.11 -c "import tkinter,sys;assert sys.maxsize>2**32" >nul 2>&1
if errorlevel 1 goto local
py -3.11 -m venv "%ENV%" || goto fail
goto deps
:upgrade
"%LOCALAPPDATA%\EvelK\Subtitles-v1\Scripts\python.exe" -m venv "%ENV%" || goto fail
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
if exist "%CUDA_LIB%\cublas64_12.dll" goto engine
"%PY%" -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128 || goto fail
:engine
"%PY%" -m pip install faster-whisper==1.2.1 ctranslate2==4.6.0 imageio-ffmpeg==0.6.0 "numpy<2.3" || goto fail
"%PY%" -c "import tkinter,faster_whisper,ctranslate2,imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())" || goto fail
echo ready>"%ENV%\ready.txt"
:run
if /i "%~1"=="--ultimate" goto ultimate
if /i "%~1"=="--kotoba" goto kotoba
if /i "%~1"=="--prepare" goto prepare
set "HF_HUB_OFFLINE=1"
set "HF_HUB_DISABLE_TELEMETRY=1"
"%PY%" -X faulthandler -u local.py %*
set "APP_RC=%ERRORLEVEL%"
if not "%APP_RC%"=="0" echo Local Subtitles exited unexpectedly. Windows exit code %APP_RC%. Check the latest Local and Speech reports.
goto end
:ultimate
echo Preparing local speech denoising...
"%PY%" -c "import onnxruntime as ort; ort.disable_telemetry_events()" || goto fail
"%PY%" isolation.py || goto fail
goto end
:kotoba
echo Downloading optional Japanese Kotoba model...
"%PY%" -c "from faster_whisper.utils import download_model;print(download_model('kotoba-tech/kotoba-whisper-v2.0-faster'))" || goto fail
echo Kotoba ready.
goto end
:prepare
set "OLLAMA_HOST=127.0.0.1:11434"
where ollama >nul 2>&1
if errorlevel 1 goto needollama
ollama pull qwen3:14b || goto fail
"%PY%" -c "from faster_whisper.utils import download_model;print(download_model('large-v3'))" || goto fail
echo Local models ready. Open Start.cmd to translate.
goto end
:needollama
echo Install Ollama from https://ollama.com/download/windows and reopen Prepare Models.cmd.
goto end
:fail
echo Setup or launch failed. See the message above and README.txt.
:end
popd
pause
