# SubForge 1.8.14 · Windows test guide

Extract the complete ZIP to a new folder and run **Start.cmd**. Finish an existing queue with its original version first. Existing model downloads and compatible speech caches are shared. Keep the previous folder for rollback.

## Everyday use

Choose your movies, output and profile. Click **Run locally** and confirm the setup report. The main window shows the chosen models, range and temporary options. Open **Show advanced settings** only when you need to change something.

| Profile | Fast | Balanced | Maximum Accuracy | Ultimate Accuracy |
|---|---|---|---|---|
| Speech | Large-v3 | Large-v3 with normalization | Large-v3 + Kotoba | Large-v3 + Kotoba |
| Translator | Qwen3 14B | Qwen3 14B | Qwen3 14B | Qwen4 35B A3B |
| Secondary reviewer | Off | Off | Gemma3 12B | Gemma3 12B |
| Sensitivity | 50 | 65 | 70 | 70 |
| Minimum gap | 30 s | 25 s | 20 s | 20 s |
| Long gap rescan and cache | On | On | On | On |
| Primary translation rechecks | Off | On | On | On |
| Enhanced recovery | Off | Off | On | On |
| AI denoising and Whisper recovery | Off | Off | Off | On |
| Extra unconfirmed pass | Off | Off | Off | On |
| Suspicious and unresolved audio checks | Off | Off | Off | On, unlimited |
| Quiet gap scan | Off | Off | Off | On |
| Automatic Qwen3 fallback | Off | Off | Off | On |

Balanced is the first-run choice. Run Prepare Models.cmd for the base models. Maximum and Ultimate also need Prepare Kotoba.cmd and the local gemma3:12b tag. For Ultimate run Prepare Ultimate.cmd and install qwen4:35b-a3b. Check setup lists missing dependencies. The [install guide](INSTALL.md) covers setup. Compare keeps its own models.

### Switching and saving

- Picking a profile immediately loads its settings. The same action clears manual overrides. A change to a profile-controlled value displays **Custom** and the base profile. Running a job saves those overrides for the next launch.
- Changing the output, video styling, Japanese sidecar, embedding preferences, dashboard, reports, audio track or names leaves the processing profile intact.
- A new launch starts at Full movie with normal cache use, diagnostics off and Japanese-only off. Resuming an unfinished queue retains its original job configuration.
- On first upgrade, the saved profile from 1.8.13 receives its new preset. Review any previous custom model tags before starting. The original settings file remains unchanged. New preferences use subtitles1814.json.
- The speech cache still uses the internal Standard and Enhanced names for Fast and Balanced. An SRT input skips recognition.

### Memory and fallback

Ultimate checks available system RAM before a cold Qwen4 load. Below 15 GiB it uses the installed Qwen3 14B backup if available and different from the reviewer. Between 14 and 15 GiB it checks a second time after three seconds. An initial Qwen4 load failure can also trigger fallback. Each subsequent movie gets a fresh chance to use Qwen4. The threshold is a heuristic. Check the Active translator line in the local log. A failure during generation does not change models mid-translation.

## Short validation

1. Switch between Balanced and Ultimate. Verify that the model summary changes immediately and the output choice remains unchanged.
2. Under Show advanced settings, use Preview & input to choose a short passage with a sentence spanning two captions. Pick the original MP4. Leave Japanese-only off. Use External SRT.
3. Check setup. If a matching transcript is available it can be reused. Confirm the primary model, reviewer and intended time range. Run locally.
4. Check that linked captions read naturally together. Check the Dual report for repeated adjacent clause or broken sentence link. With Maximum and Ultimate, the reviewer gets nearby text and a proposed edit can be blocked. Ultimate also preserves open sentence punctuation. These checks are heuristic. Confirm the dialogue against the audio.
5. Reopen the application. Confirm Full movie and Normal / resume before batching. Try two short movies before leaving a large queue unattended.

Keep comparisons private. The Local, Dual and Batch reports can include local paths and dialogue.
