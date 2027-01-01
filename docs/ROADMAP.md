<img align="right" src="../assets/subforge-small.png" width="80" alt="SubForge">

# SubForge roadmap

**Proposed priorities after 1.8.22 · December 2026**  
[Installation](INSTALL.md) · [User guide](USER-GUIDE.md) · [Release history](../CHANGELOG.md)

The first goal is to queue a dozen movies, leave the PC overnight and know exactly which outputs are ready in the morning. The version numbers below are planning targets. No features listed here are shipped commitments or scheduled dates.

## What exists today

Version 1.8.22 includes offline speech replay, contextual translation, weighted speech recovery, preflight checks, local transcription and translation, four profiles, batch progress, file-level resume, translation checkpoints, optional quiet-gap scanning, manual review, selectable subtitles and hardcoded copies. The proposed work builds on those capabilities. Keep normal media processing local, preserve original movies, and keep confirmed names optional.

## Release sequence

| Target | Priority | User outcome | Depends on |
|---|---|---|---|
| 1.8.9 | Released | Discover setup or destination problems before leaving the PC | Existing launcher, model and output checks |
| 1.8.10–1.8.21 | Incorporated | Context, speech recovery and model review | [Change history](../CHANGELOG.md) |
| 1.8.22 | Released | Replay a speech report and preserve existing captions | [Replay guide](TEST-1.8.22.md) |
| Next | High | Validate unattended batches across different titles | Completion, watchability, timing and recovery after interruption |
| 1.9.0 | High | Evaluate sentence reconstruction and selectable dialogue styles | Comparison samples and listening tests |
| 1.9.1 | High | Refine wording and verify regressions | Batch comparisons |
| Later | High | Recover a long batch without repeating successful work | Reliable per-file checks and saved job state |
| Later | High | Keep a Kodi library tidy and verify the exported copy | Per-stage queue results |
| 1.10.0 | Medium | Compare speech and translation changes on the same evidence | Repeatable test clips and versioned settings |
| Research | Optional | Translate and restore video in one local queue | Windows benchmark, offline verification and model terms |
| 2.0.0 | Longer term | Install, update and manage queues from a unified Windows app | Stable job formats and migration tests |

## 1.8.9 — Earlier release

[Check setup](USER-GUIDE.md#check-setup-and-launch) reviews selected tracks, local models, expected reuse, filenames and destination space. Launch and resume use the same checks. The main window and dashboard now display SubForge. Next priority is validating the translation and speech tests.

## Later — Unattended queue and recovery

- Add pause after current file, orderly stop, retry failed files and retry export only. Preserve a queue with per-file settings and completed stages.
- Allow a temporary offline destination to recover through bounded retries. Keep completed local subtitles and clearly distinguish translation success from delivery failure.
- Add a dashboard warning for stale progress, model fallback and repeated retries. Show current stage, last successful cue and last update separately.
- Create a morning summary with output links, errors, fallback paths, unresolved cue counts and a short review list. Keep name suggestions informational unless the user explicitly requests stricter checks.

**Ready when** a 12-input test survives a restart, an unavailable share and an encoder failure. Successful files remain untouched, failed exports can restart from existing subtitles, and each input has a recorded outcome.

## Later — Kodi and video delivery

- Offer a separate export directory and a Kodi preset with an English default track. Let users retain sidecars in a local archive outside scanned movie folders.
- Add optional plain `Movie.srt` naming alongside `Movie.en.srt` with collision checks and a preview of the chosen paths.
- Verify output language, default disposition, readable cue count, duration and audio streams. Explain when playback settings may still hide a valid track.
- Show estimated versus actual hardcoded size and warn on HDR or unusually low bitrate before encoding.

**Ready when** a sample matrix covers Kodi on Windows and Fire TV plus VLC, MP4 and MKV selectable tracks, SDR hardcoding, an existing subtitle stream and a destination collision. No original or pre-existing sidecar is overwritten.

## 1.10.0 — Measurable quality improvements

- Save named presets and compare a fixed range with one option changed. Record model tags, selected track, profile, cache use and runtime.
- Add a local viewer for high-priority lines, the corresponding Japanese, alternative text and replay of the surrounding audio.
- Test adaptive quiet recovery against known silent scenes, quiet dialogue and overlapping speakers. Keep manual spellings optional. Use new passes only where testing shows a benefit.
- Track missed spoken lines, invented captions per silent minute, timing drift, reading speed, unresolved translations and processing time per movie hour.

**Ready when** the same clips can be rerun from a saved preset, a reviewer can export a corrected SRT without changing the original, and a comparison report explains both gains and regressions. Do not change defaults based on cue count alone.

## Research — Optional local mosaic restoration

Keep the current subtitle workflow as the default. Offer three jobs in one queue covering translation only, restoration only, or both. Make restoration an optional installation. AI generates plausible replacement detail and cannot verify what the original pixels showed.

### Engines to evaluate

| Candidate | First evaluation |
|---|---|
| [Kukkiri](https://github.com/treehog2/kukkiri) | Start with its command-line interface. Compare kiyo-v4 for speed with [kiyo-ltx](https://github.com/treehog2/kukkiri/blob/main/docs/kiyo-ltx.md) for larger regions. Check progress, skipped files and interrupted jobs. |
| [Jasna](https://github.com/Kruk2/jasna) | Compare BasicVSR++ with the fast baseline. Assess supporter-only LTX separately. Use local SSD storage for processing. |
| [PH-SR Studio](https://huggingface.co/ppphhh26/PH-SR-Studio) | Evaluate regional super-resolution. Verify unattended operation, region detection and offline use before considering integration. |

Call separately installed tools first. Review code and model terms before distributing any components. Keep paid features optional and identify any activation requirements before starting a queue.

### Overnight workflow

1. Check available memory, installed models, local scratch space and destination space. Offer a short preview with an estimated time and output size.
2. Translate from the original audio, save the SRT and release translation models from GPU memory. Run restoration separately, one GPU job at a time.
3. Verify duration, audio and subtitle sync before embedding or burning captions. Preserve the original and copy verified results back to the library. Keep the SRT available if video processing fails.
4. Save progress per stage. Resume without repeating successful translations. Report skipped, failed and completed stages separately.

**First benchmark** — On Windows with an RTX 5070 Ti (16 GB VRAM) and 32 GB RAM, compare the same short 1080p clips with no, sparse and heavy synthetic pixelation. Use authorized footage with a clean reference. Measure setup separately from processing speed, peak VRAM and RAM, temporary disk use and final size. Check flicker, changes outside masked areas and sync. Confirm offline operation after setup and interrupt a longer job to test resume before estimating a full overnight batch.

## 2.0.0 — Windows application and upgrades

- Provide a guided installer with a component selector, disk estimates and repair checks. Keep a portable option and existing downloads reusable.
- Bring setup, queue management, live progress and reports into one interface. Preserve a local HTML dashboard for long sessions.
- Add a documented command-line queue format for scheduled jobs and an offline configuration export that excludes dialogue and personal paths by default.
- Migrate settings, checkpoints and compatible caches with a backup and tested rollback. Publish versioned guides and release notes with each build.

**Ready when** clean installation, upgrade from 1.8.8, offline reuse, interrupted migration and rollback pass on a Windows test machine.

## Checks for every release

1. Use synthetic or authorized clips with known dialogue and silence. Keep private media and logs out of Git.
2. Test a fresh run, cache hit, forced rerun, interrupted job, SRT-only translation and manual video export.
3. Confirm that normal processing works without internet after preparation and that existing user files survive failures.
4. Report results per profile against the previous release. Update the installation guide, controls reference and changelog whenever behaviour changes.
