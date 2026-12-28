EvelK Local Subtitles 1.2 | Windows x64 | Local translation edition

First use
1. Extract to a new folder. Leave the 1.0 and 1.1 environments in place.
   The launcher reuses 1.1 and the CUDA libraries if available.
2. Install and start Ollama for Windows from https://ollama.com/download/windows
   For extra isolation set the Windows user environment variable
   OLLAMA_NO_CLOUD to 1, then quit and restart Ollama. This applies to
   your entire Ollama installation. See https://docs.ollama.com/faq
3. Run Prepare Models.cmd with internet access. This installs missing
   prerequisites, downloads qwen3:14b (9.3 GB) and caches Faster-Whisper
   Large-v3 (about 3 GB if missing). Wait for "Local models ready".
   Allow 25 GB free for a fresh install. If prompted, allow Python 3.11.
   On an existing installation previously downloaded files may be reused.
4. Disconnect the internet if desired. Leave Ollama running. Open Start.cmd.
   The translation program uses only the local service 127.0.0.1:11434
   and local model files. No API key, cloud drive or external inference.
   Use local folders if you do not want cloud sync or NAS traffic.

Quick test
Select a movie and check Preview to test five minutes. Select the Japanese
audio track by its position among audio tracks (1 = first). Or select a
Japanese .ja.srt or .jp.srt directly to process all of it without the movie.
Input SRT must be UTF-8, numbered, non-overlapping with comma milliseconds.
Do not select both a movie and its own transcript in the same job.
Select multiple files for batch processing. Console shows progress.
Classic.cmd retains the previous direct Whisper workflow and folder mode.

How it works
All selected movies are transcribed first with 1.1 speech detection and
filtering, then the speech model is released. The Ollama translation pass
uses 10 cues plus up to three prior and two following cues as context.
The model sees subtitle text and timing only. It has no image or audio
access and cannot restore missing speech or verify the speaker.
Real short phrases can be misclassified. Try Sensitive with quiet speech.
Source timing is preserved for retained cues. Existing Japanese SRTs pass
through the same text filters as new transcripts. English is wrapped at
42 characters. Long lines and fast reading speeds are flagged for review,
not forcibly deleted. Output may contain [unclear] or incorrect guesses.

Files beside Movie.mp4
Movie.local.ja.srt       New transcript, reused on subsequent runs
Movie.local.en.srt       English translation with the same retained timings
Movie.local.review.json Optional flagged text only, if there are flags
Movie.local.progress.json  Temporary local checkpoint, removed on success
Preview adds .preview before .local. Existing inputs are never overwritten.
Choose the original input again to resume after a failure. Move earlier
.local files aside to start over or change tracks or detection settings.
If the original movie changes you MUST move the old local files aside.
Run reports live in %LOCALAPPDATA%\EvelK\SubtitleReports and may contain
file paths and text. The review file contains dialogue. Review it before
sharing. Do not share logs or checkpoint files for routine text cleanup.

Optional manual cleanup
Check Save flagged text before translation. Inspect the review JSON.
If desired, give a trusted reviewer only selected entries with this request:
"Use the Japanese and draft English to improve only clear translation
errors. Skip uncertain lines. Return a plain JSON object mapping the
original quoted cue numbers to single-line English corrections, with
no markdown or commentary." Example format is {"7":"Are you tired?"}
Save as UTF-8 .json. Check proposed changes before applying. In Start.cmd
click Apply reviewed edits and choose the exact matching local English SRT
and the corrections JSON. IDs refer to the generated English file, never
the raw source. A new .edited.srt is written. No files are uploaded by
this utility. Optional external services may consume their own credits.

Troubleshooting
If CUDA fails, check NVIDIA drivers and the Visual C++ x64 Redistributable.
Close GPU-heavy applications. "ollama ps" shows where Qwen is running.
For a transcript-only test use an existing Japanese SRT. Check reports
for failures. If models are missing rerun Prepare Models.cmd while online.
