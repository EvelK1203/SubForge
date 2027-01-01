# SubForge 1.8.13 · Windows test guide

Finish any active queue in the old version. Extract this ZIP into a separate directory. Start with Start.cmd. Existing Python environments, downloaded models and local cache folders are reused. The first launch reads the previous preferences, enables the unresolved MP4 retry for Ultimate, and writes future changes to subtitles1813.json. Keep the previous folder for rollback. Existing checkpoints are version-sensitive.

## 1. Check the audio changes using the original movie

Select Ultimate Accuracy, External SRT and the original MP4. On Translation click **Apply preset for current profile**. Confirm qwen4:35b-a3b as primary and gemma3:12b as secondary. The preset changes model and review choices once. It preserves the speech profile, preview and output choices.

| Tab | Options |
| --- | --- |
| Preview & input | Save Japanese SRT on. Check the audio track. |
| Speech | Japanese transcript only off, diagnostic comparison off, sensitivity 70, gap 20. Enable Rescan, Enhanced recovery, AI denoising if prepared and Whisper recovery. |
| Quality | Recheck suspicious audio on. Keep optional review files on. |
| Recovery | Unresolved audio retry on, timing confirmation on, short phrases on, save unconfirmed on. Enable **Recheck unconfirmed speech twice** for the extra recognition test. |
| Advanced | Quiet gap scanning on. Use 0 for unlimited targeted windows during testing. |
| Cache | Force fresh speech and translation for an independent audio test. |

Set Start and Duration for a short section containing the suspected error. Use Check setup and confirm the applied settings. Run locally. Inspect the English and Japanese SRTs together with Local, Speech, Dual, Review and Batch reports. A preview uses the movie timeline. Recognition windows can shift at preview boundaries.

- **Clipped start**. On a close suffix match, a third raw window must agree with the longer phrase. A short missing prefix and an elongated question ending can qualify. The app checks timing context, protected spellings, numbers and polarity. It never joins fragments. The correction is for English translation. The Japanese transcript stays unchanged. Look for Third audio window and third window confirmed clipped start.
- **Suspicious drafts**. Maximum and Ultimate use a separate prompt without surrounding dialogue for flagged source text. With dual review the secondary model evaluates support. Otherwise the primary performs the check. An unsupported or ambiguous draft becomes [unclear]. The Dual report records the decision. This is a heuristic check and can still miss errors.
- **Unresolved audio retry**. When enabled, Ultimate tries unresolved English captions against the MP4 after translation. It may keep [unclear] when evidence remains weak. A Japanese SRT has no audio to recheck.
- **Optional extra recognition**. The unconfirmed pass tries two additional raw windows on eligible review candidates, even when saving a separate review file is off. Both must independently match the timing and text of the original candidate. Overlaps, stock phrases and weak matches stay excluded. Check the unconfirmed summary in the speech diagnostics. This switch changes the speech cache key and adds processing time.

## 2. Check cached translation and unattended operation

For a faster translation-only comparison, leave the extra pass off if the cached transcript was created without it. Choose the same original MP4, speech settings and range. Set Cache to New translation using cached speech. Verify a cache hit in Check setup before running. A miss runs recognition. The MP4 audio checks still run when enabled.

Before a long batch try two short jobs and check output locations, model names and the dashboard. The console lists actionable IDs separately from informational counts. The combined review file keeps all flags. The separate Review and Info files remain available for Ultimate with optional reports enabled.

The preflight range is a rough GPU planning estimate using a two-hour, approximately 360-caption workload. Additional listening, hardware, caches and dialogue density affect it. Encoding, embedding and transfers are excluded. Live progress uses completed jobs for a separate finish estimate.

## Presets and fallback

Standard selects Qwen3 14B with uncertain-line review off. Enhanced selects Qwen3 14B with selective review. Maximum selects Qwen3 14B with Gemma3 12B. Ultimate selects Qwen4 35B A3B with Gemma3 12B and enables both targeted and unresolved audio checks. Dual review requires different local models. Compare uses its own settings.

Automatic fallback applies to the exact primary tag qwen4:35b-a3b. Under 16 GiB free Windows RAM before cold loading, missing weights or an initial model load failure can trigger local qwen3:14b for the rest of the queue. It must be installed and differ from the reviewer. A later generation failure does not silently switch models. No fallback is used in Compare. See the Local report for the actual model.
