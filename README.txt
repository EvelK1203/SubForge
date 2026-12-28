EvelK Local Subtitles 1.1 | Windows x64

UPGRADE
Extract everything into a new local folder. Keep version 1.0 installed.
Double-click Start.cmd or drop MP4 files onto it. This creates a separate
Python environment under %LOCALAPPDATA%\EvelK\Subtitles-v11. It uses the
existing 1.0 CUDA libraries if available. New installations need Python
3.11 (offered via winget) and up to 12 GB free. The first job with speech
downloads the Faster-Whisper Large-v3 model (about 3 GB) from Hugging Face.
The download can appear idle. Leave the console open. The model is cached.
Media stays local. No API key or credits required.

FIRST COMPARISON
Select the same MP4. Check Comparison copy and Also create Japanese
subtitles. Leave the other options off, use the Japanese audio track
(1 = first audio track), and click Create subtitles. Keep the PC awake.
Movie.v11.en.srt and Movie.v11.ja.srt appear beside Movie.mp4.
Select the new file manually in your player if the old one loads.
Preview adds .preview before the language and stops at five minutes.
Normal mode writes Movie.en.srt and optionally Movie.ja.srt. It skips
existing targets and respects Movie.srt and Movie.jp.srt in full runs.
Move any previous comparison files aside before repeating a comparison.
The utility never edits the MP4. No empty SRT is written for silence.

FILTERING
Silero VAD detects speech. Nearby regions are grouped with padding,
decoded separately and placed back on the original movie timeline.
English and Japanese passes can have different cue boundaries.
Weak repetitive guesses and extended stock phrases may be removed.
Ambiguous repeats are kept for review. Some mistakes can survive.
The 8-second display limit trims long cues without moving later ones.
Enter 0 to disable the cap. Try Sensitive for missed soft speech.
This may allow more noise through. Force CPU is slower and uses INT8.

REPORTS
Click Open run reports or open %LOCALAPPDATA%\EvelK\SubtitleReports
in File Explorer. A timestamped UTF-8 log is saved for each batch
with work to do. Look for Loaded on cuda, elapsed times, and filtering
details. Reports include local paths and dialogue snippets. Review them
before sharing. Total run time includes model loading, not setup.
If a GPU error occurs, update NVIDIA drivers and check version 1.0
is still installed. Try Force CPU. For DLL errors install the Microsoft
Visual C++ x64 Redistributable. For setup errors rerun Start.cmd.
