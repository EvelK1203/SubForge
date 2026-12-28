EvelK Local Subtitles 1.0 | Windows x64

Extract the ZIP to a local folder. Double-click Start.cmd, or drop MP4 files
or a folder onto Start.cmd. Use the picker for large batches or unusual names.
The first launch offers Python 3.11 through winget if needed, then installs
PyTorch CUDA 12.8, OpenAI Whisper and FFmpeg via imageio-ffmpeg in a private
environment. Allow 12 GB free on your Windows drive and keep the console open.
The model downloads on the first job. No API key or media upload is involved.

Choose a movie and check Preview to test the first five minutes.
Select the Japanese audio track by position among audio tracks, starting at 1.
Leave Force CPU unchecked. Look for "Using cuda" in the console.
When satisfied, run again with Preview unchecked. Progress is in the console.
Keep the PC awake. Ctrl+C stops the running job. Completed files are kept.

Example for Film.mp4
Film.preview.en.srt    Five-minute preview
Film.en.srt            English subtitles
Film.ja.srt            Optional Japanese transcript with independent timing
Existing target files are skipped. Film.srt also skips the full English pass.
Move an existing subtitle aside to regenerate it. Originals are never edited.
Review names and quiet scenes for errors. Only speech is processed, not signs.
Two MP4s with the same name in different folders get separate outputs.

Troubleshooting
If winget fails, install 64-bit Python 3.11 with Tcl/Tk and the Python launcher
from python.org and reopen Start.cmd. For DLL errors install the Microsoft
Visual C++ x64 Redistributable. For CUDA problems update your NVIDIA driver
or try Force CPU. Check folder write access for NAS files.
If downloads fail, check connectivity and rerun. To reset this utility's
environment remove only %LOCALAPPDATA%\EvelK\Subtitles-v1 and run again.
Whisper caches large-v3.pt under %USERPROFILE%\.cache\whisper by default.
Other Whisper applications may share this model.
