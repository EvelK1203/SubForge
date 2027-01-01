# SubForge 1.8.20 · Contextual translation

Extract the entire ZIP into a new folder. Keep the previous installation for rollback. Run **Start.cmd** and confirm the window says 1.8.20. No new models are required.

## Compare two full Japanese SRTs

1. Put a Japanese reference SRT and an independently transcribed Japanese SRT in separate test folders. Keep any existing English subtitles outside these folders to make the new files easy to identify.
2. Choose both Japanese SRTs together. Select **Ultimate Accuracy**, **Full movie** and **External SRT**. Keep **Japanese transcript only** off. For a controlled test use qwen4:35b-a3b with gemma3:12b as reviewer.
3. Choose **New translation using cached speech** under Cache. Run locally. SRT inputs bypass audio recognition. Keep the same models and settings for both inputs.
4. Save the two English SRTs and the Local and Dual reports. Check the active model in the Local log, especially if fallback is enabled. Compare by timestamp since cue numbering can change.

## What to check

Look for repeated dialogue with consistent meaning, idiomatic regional expressions, preserved speaker roles and appropriate handling of words that sound alike. Check the local log for Japanese SRT import, Film context and Context correction. Compare actual meaning against audio where possible. Similar wording alone is not proof of accuracy.

Ultimate normalizes overlapping Japanese input in memory. It removes standalone sound labels such as [音楽] and [拍手], sorts by start, combines simultaneous lines and trims the earlier caption at the next start. The source file stays intact. Model comparison uses this importer for Japanese input. Other profiles and English export validation remain strict.

The selected time range supplies the context. Possible readings are advisory unless supported by a specific construction and phonetic or repeated-line evidence. Only the translation copy changes. The existing Japanese transcript and speech caches remain available. A previous Ultimate translation checkpoint cannot provide this build's new context, so start a new translation.

See [the previous full test guide](TEST-1.8.18.md) for speech settings and diagnostics.
