# SubForge 1.8.10 test guide

Extract this entire ZIP to a new local folder and open Start.cmd. The existing Python environment, downloaded models and preferences are reused. Keep 1.8.9 available during testing. No new downloads are needed for existing Ultimate users unless you choose additional Ollama models.

## 1. Test Whisper recovery first

Select the original MP4 with Japanese audio in the main window. Choose External SRT and Ultimate Accuracy.

| Where | Setting |
|---|---|
| Preview & input | Start 69:13, Duration 9:16, same audio track as the original run |
| Speech | Sensitivity 70, Gap 20, Bypass Silero off |
| Speech | Rescan long gaps, Enhanced audio recovery and AI denoising on |
| Speech | Japanese transcript only on, Diagnostic comparison off |
| Speech | Whisper recovery on |
| Preview & input | Limit Kotoba off if available |
| Cache | Normal / resume, Keep Japanese transcripts on |

Use Check setup then Run locally. This preview covers 01:09:13 through 01:18:29. Preview timestamps stay on the original movie clock. The Japanese-only switch saves Japanese output automatically. No translation or Ollama is needed.

The extra pass scans gaps left by normal recognition. It tries the original audio, a compressed version with selective gain and a denoised version. AI denoising uses the existing GTCRN model. With AI off the third version uses spectral filtering. The recognizer works without Silero and uses word times. A line needs matching normalized text and overlapping timing on the original and at least one processed version. The passes use the same speech model, so shared mistakes remain possible.

Open local reports. Look for the new Local log and Speech JSONL. Search for "whisper summary" and "whisper review only". The latter records processed-only agreement for listening without inserting the phrase. A Speech-*.whisper.ja.srt appears there only for new accepted lines. A combined preview ending in .ja.srt appears by the movie when any lines survive. An empty Japanese-only test with no confirmed lines records completion without an SRT. Check for worker errors if no summary appears. A cached final result skips new diagnostics.

Repeat on a known silent passage with the same settings. The aim is zero new dialogue in that control. Listen to any additions. For a matched baseline, repeat with only Whisper recovery off. Force fresh speech and translation on Cache requests fresh work if needed. The toggle has a separate final transcript cache. Both modes can reuse the same primary recognition. The older Advanced quiet check runs during translation only.

## 2. Compare translations separately

Use your existing full Japanese SRT for all models. The reference should be a cleaned English SRT on the same timeline. Both files must use UTF-8 and non-overlapping SRT cues.

1. Start Ollama and open Compare. The tab uses its own files and settings.
2. Choose Japanese SRT and optionally English reference. The English reference is used only in the reports.
3. Click Refresh installed models. Click entries to toggle selection. Check the highlighted names. Common installed tags are preselected. No models are downloaded automatically.
4. For an initial comparison, try qwen3:14b, qwen3.5:9b and gemma3:12b if installed. Add qwen4:35b-a3b last if available. Watch system memory on the first run. Close other heavy applications before testing a large model.
5. Select Fresh benchmark for comparable full-run timings. Leave it off to resume after an interruption using the same file path and local model. An interrupted fresh run becomes the next resume target.
6. Click Run comparison inside the tab. Leave the console open and avoid running a normal batch at the same time.

All models receive the same full Japanese input with Ultimate text checks, independent uncertain-line review and no dual review or shared automatic name glossary. Standard preview limits and embedding settings are ignored. Each successful model gets its own English SRT. The app requests an unload after each model. It continues after individual model failures. Models must support the local Ollama chat and structured output requests.

## Results

Open the new timestamped directory under the Japanese filename stem plus .comparison. Results update after each model. Previous directories are preserved.

- Comparison.html puts translations beside the Japanese and optional reference by overlapping times. Search by time or wording. A reference line can overlap multiple rows.
- Performance.json records timings including model loading, resume status, errors and peak samples of whole-system RAM and GPU usage. Samples are taken about every three seconds. Missing counters mean unavailable. GPU reporting uses nvidia-smi.
- Quality.json contains cue counts, quality flags, retries, unresolved issues, missing timing overlaps and reference cue IDs with low word overlap. These are review prompts. They do not measure translation accuracy or establish that the reference is correct.
- Inputs.json and Comparison.log identify the settings and run history. Reports can contain local paths and dialogue.

After testing, reset Start and Duration to zero and turn off Japanese transcript only and Whisper recovery before returning to your normal batch. Keep Save Japanese SRT beside the movie off for English-only Kodi folders.
