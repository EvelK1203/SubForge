# SubForge 1.9.0 beta 2 · Windows x64

**Full replacement for beta 1.** The Restoration selector now appears below Processing mode in both video modes. Save Japanese SRT starts unchecked on each launch, including when loading older preferences. Transcript caching is independent.

This preview adds an optional local video queue. The stable download remains [1.8.22](https://github.com/EvelK1203/SubForge/releases/tag/v1.8.22). Use a separate folder. The existing PDF describes the stable translation controls. This page covers the beta.

## First run

1. Extract the complete beta ZIP into a new folder. Open **Start.cmd**. Existing users share the Python runtime, installed models, translation caches and movie outputs with 1.8.22. The beta has separate preferences and pending queue lists. Finish existing jobs before testing. Use a separate folder of source copies if you need isolated results.
2. New users can follow the [translation setup](INSTALL.md). For restoration, install the NVIDIA Windows edition of [Kukkiri](https://github.com/treehog2/kukkiri/blob/main/docs/windows.md) separately and check its requirements and model terms. SubForge uses the installed kukkiri.cmd. It does not bundle Kukkiri or model weights. Allow internet access for the first model downloads. Test offline operation before relying on it.
3. Choose a short authorized non-nude MP4. Avoid personal or sensitive footage. Use Full movie, turn off Japanese-only and diagnostics, and leave the console open. This beta accepts whole MP4s for the two video modes. Use a separate short clip for a preview.
4. Select **Processing mode**, then **Check setup** and **Run locally**. Check setup verifies paths and space. Kukkiri checks its models at run time. On a custom installation, select the installed kukkiri.cmd when prompted.

| Mode | What happens |
|---|---|
| Translate only | Default. Uses the existing subtitle workflow. No Kukkiri installation needed. |
| Restore only | Skips Ollama and translation. Creates a separate restored movie beside the MP4. |
| Translate + restore | Translates the original soundtrack first. Keeps the English SRT even when the video stage fails. Runs restoration next, then the chosen export. |

**Quality** selects kiyo-ltx-v1.2. **Fast** selects kiyo-v4. Kukkiri decides which regions to process. Generated detail can be wrong. Quality can use the faster model for small areas. Review the result before keeping it.

## Results and recovery

- External SRT creates Movie.restored.mp4 and a matching Movie.restored.en.srt. The translation output for the original is preserved. Embedding creates a restored MP4 or MKV with selectable subtitles. Hardcoding re-encodes the restored copy with permanent English text. Existing files are preserved with numbered names. Avoid very long filenames near Windows path limits.
- The video queue handles one movie at a time. Its estimates are broad planning ranges for restoration only. Time depends on scene content, system load, model setup and resolution. Memory and GPU readings are system-wide samples for GPU 0. The first download can take a while.
- **Stop after current movie** pauses between files. **Resume video queue** opens the local queue directory. Select the dated folder and its queue.json. Completed movies and skipped inputs are left alone. Failed stages retry using saved subtitles or validated intermediate video when available. An interrupted stage may restart from its beginning. Keep the same paths, files and drive letters.
- **Open local reports** opens the current run under %LOCALAPPDATA%\\EvelK\\VideoQueue190. Each numbered folder has job.json and stage logs. summary.json records the batch outcome. resources.json shows the current session. Failed jobs retain working files for recovery. Delete the dated folder when you no longer need to resume. Keep at least two movie copies worth of local space plus model, encoding and temporary storage. Also allow space at the destination.
- **Skipped** means Kukkiri declined the clip or reported zero restored frames. A completed translation is retained. **Done** checks readable video, duration and audio stream count, plus subtitle presence for embedding. This cannot guarantee picture quality, playback compatibility or lip sync.

## Feedback for beta 2

Try a single short clip, then a two-file queue. Compare both quality settings on the same source. Check subtitles at the start and end, try Stop after current movie, then resume. Report the mode, model, GPU, time, any confusing controls and whether the result played correctly. Remove filenames, paths and dialogue before sharing errors. Do not post private videos or raw logs in public issues.

[Report feedback](https://github.com/EvelK1203/SubForge/issues) · [Stable guide](USER-GUIDE.md)
