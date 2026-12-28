EvelK Local Subtitles 1.3 | Windows x64

UPGRADE FROM 1.2
Extract this ZIP into a new folder. Keep existing 1.0 and 1.1 runtime folders.
Start Ollama, then run Start.cmd. Existing Large-v3 and Qwen3 14B downloads
are reused. For optional Japanese Kotoba-Whisper v2.0, run Prepare Kotoba.cmd
once online before selecting it. No new model is required for English output
from Japanese SRTs. No paid service, API key or media upload is required.

FIRST INSTALL ONLY
Install Ollama from https://ollama.com/download/windows and start it.
Run Prepare Models.cmd online. It can offer Python 3.11 using winget and
installs the runtime, Large-v3 and Qwen3 14B. Allow 25 GB for a fresh install.
If necessary install Python 3.11 x64 with Tk and the launcher. Update NVIDIA
drivers and Microsoft VC++ x64 runtime if CUDA or DLL errors occur.
Start.cmd uses the local server at 127.0.0.1:11434 and offline model loading.
After prep you can disconnect. To disable Ollama cloud features globally,
set user environment variable OLLAMA_NO_CLOUD=1 and restart Ollama.
Store files locally if you do not want network-share or cloud folder traffic.

TRANSLATION
Open Start.cmd. Select one or more MP4s or Japanese UTF-8 SRTs, or drop
them on the launcher. Do not mix a movie with a transcript of the same name.
Enter preview minutes from the start, e.g. 0.5, 2.5 or 15. Use 0 for full.
Range 1 second to 1440 minutes, rounded to seconds. Previews produce SRTs
only. A cue crossing the end of an SRT preview is trimmed at that time.
A preview with no detected dialogue may not produce a file.
For MP4 choose the audio track by position (1 = first). Large-v3 is default.
Compare models using the same MP4 preview. SRT input bypasses both speech
models and voice detection. Sensitive helps soft speech but may admit noise.
Classic.cmd offers the direct Whisper mode with folder processing and CPU.
Classic uses Large-v3 only and has a separate preview minutes field.

QUALITY
Second pass (on) reconsiders uncertain or suspicious cues in the same local
Qwen model with wider context. It cannot hear missing words or see the movie.
Dialogue only (off) removes likely nonverbal kana sounds. It can miss short
actual responses. The normal filter also skips some mixed-script text and
likely media captions. Check logs for skipped material, including possible
false positives in multilingual dialogue. Repeated Japanese terms carry
earlier examples across batches. Optional name hints apply to the batch.
Use Japanese=English separated by semicolons, e.g. トーマ=Tōma;トウマ=Tōma
Hints guide the model, not a guaranteed replacement.
Review JSON (on) is saved only for flags. Long gaps and short/long display
times alone are reported separately. Timing follows retained source cues.
Use Open local reports for timings, GPU allocation if available, decisions
and errors. ETA is per translation pass. Loading reports every 20 seconds.
Reports and progress files can contain paths and dialogue.

OUTPUT AND RESUME
.v13 filenames separate new results from old files. Tags identify preview
seconds, model, track and settings. New movie transcripts are saved before
the extra translation filters. The English file may have fewer cues.
Existing transcripts and English outputs are reused. Reselect the same
input and settings after interruption to resume from .progress.json.
Move matching outputs and progress files aside before replacing input with
different content under the same name or requesting a fresh run.
For optional manual text review share only selected .review.json entries.
Ask for a JSON object mapping quoted English cue IDs to revised single-line
English text, e.g. {"7":"Are you tired?"}. Check the edits before applying
them to the matching generated English SRT. A separate edited copy is saved.
Never use old edit IDs with a newer translation.

MP4 EMBEDDING
Enable automatic embedding for full movie jobs or select Embed existing SRT
files now on the MP4 tab. Manual embedding requires no Ollama session or AI.
Choose full English SRT and optionally Japanese. A new .subtitled.mp4 is
created beside the movie. Allow free space for another copy. Originals and
external SRTs remain intact. The original streams are copied, existing subs
retained, new selectable tracks converted to mov_text. Formatting may change.
English default is a player preference hint. If turned off the new English
track is not explicitly marked default, but a player may still select it.
Track checks and subtitle cue count verification run before publishing the
new file. A pre-existing destination blocks saving. To embed an edited copy
first move the earlier subtitled MP4 aside. Embedding does not fix sync.
