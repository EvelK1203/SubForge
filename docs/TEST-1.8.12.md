# SubForge 1.8.12 · Windows test build

Finish outstanding jobs in your current version. Extract this ZIP to a separate folder and run Start.cmd. Keep the previous folder for rollback. On first launch the app reads your 1.8.11 settings if present. Saving uses subtitles1812.json. The local environments and model stores are shared. Leave the existing cache and checkpoints in place. New translation checkpoints and deep whisper cache entries use updated identifiers.

## Test 1 · Compare translations

1. Choose the complete Japanese SRT and cleaned English reference on Compare. Use the original full transcript to keep the speech input fixed.
2. Click Refresh installed models. Select **Review pairs A/B only (Gemma)**. Enable Fresh benchmark and leave the text, name and memory checks on. Click Run comparison.
3. Compare uses Qwen3 14B and Qwen4 35B A3B as translators, each with Gemma3 12B as reviewer. The primary judges proposed changes. Compare never switches to a smaller fallback. Check Inputs.json for the exact tags. The legacy A/B/C option also runs Qwen4 with Qwen3.5 9B.
4. Check both SRTs and compare by time, since line splitting can change cue numbers. Check the opening conversation and any lines previously containing unrelated references. Review Comparison.log, Quality.json, Performance.json and the audit files. Zip the whole timestamped results folder. It contains subtitle text and may contain local paths. Keep it private.

## Test 2 · Audio and batch checks

On Recovery choose **Apply model and review preset for current profile** after choosing the profile. The button changes these settings once. Switching profiles alone preserves custom model choices.

| Profile | Primary | Recheck uncertain lines | Secondary | Targeted and unresolved MP4 checks |
| --- | --- | --- | --- | --- |
| Standard (fast) | qwen3:14b | Off | Off | Off |
| Enhanced (balanced) | qwen3:14b | On | Off | Off |
| Maximum Accuracy | qwen3:14b | On | gemma3:12b | Off |
| Ultimate Accuracy | qwen4:35b-a3b | On | gemma3:12b | On |

Verify the tags on Cache and Quality. Run Check setup before processing. Presets do not install models or toggle AI denoising. See the [previous guide](TEST-1.8.11.md) for model preparation and speech controls.

- Use Ultimate, an MP4, External SRT and Japanese transcript only off. Test a known quiet section with a confirmed line and a silent section. Set sensitivity 70, gap 20, Rescan and Whisper recovery on, short phrases on. Use fresh speech for this test. When two processed readings agree and the first raw pass misses the phrase, a different raw window can corroborate it. Processed-only matches still stay out of the subtitles.
- Compare suspicious lines with the audio. The app prioritizes unusual word boundaries for targeted rechecks. For previously unclear text, a reviewer alone cannot substitute a guess. A separate source check or matching audio readings and translation verification can recover it. Checks are heuristic and can miss errors or flag good dialogue.
- For normal jobs the fallback switch applies to the exact primary tag qwen4:35b-a3b. When available Windows physical RAM is below 16 GiB before a cold load, the tag is missing, or the initial load fails, the app can use installed local qwen3:14b for the rest of the queue. It must differ from the reviewer. The threshold is a conservative estimate. A later generation failure does not trigger a silent model change. Check the Local log for Fallback and Active translator. With fallback disabled the requested model must load.
- Before a long unattended batch, run two short MP4 jobs together and confirm English output beside each movie and actual model names in the log. Send Local, Speech, Batch and Dual reports with any unexpected results.
