# SubForge 1.8.21 · Full movie speech test

Extract this build into a separate folder, run **Start.cmd** and verify the version. Existing local models can be reused. Keep the previous installation and reference subtitles.

1. Select the original MP4. Choose **Ultimate Accuracy**, **Full movie**, **External SRT**. Keep the default speech recovery settings. Enable Japanese SRT export and leave Japanese transcript only off.
2. For this benchmark select **Force fresh speech and translation** under Cache. Keep the same audio track, qwen4:35b-a3b and gemma3:12b. Close memory-intensive apps for more comparable timings.
3. Run locally. Keep the generated Japanese and English subtitles, Local, Speech, Dual, Review and Batch reports. Prior outputs may cause a numbered filename. Compare timestamps, since recovery can change cue numbers.

## What changed

Ultimate's final Whisper recovery pass revisits up to 120 short windows with original and processed audio. It can run up to 16 extra confirmations for lines without a detector or previous reading. Staggered turns require agreement with Kotoba and two fresh passes. This does not separate speakers or reconstruct fully masked words.

The Local report shows Dialogue recovery and Dialogue summary. A possible end credits entry marks a rhythmic tail after a long pause in a full movie. It skips additional retries there and keeps existing captions. It cannot identify credits visually. If the extra stage fails, an explicit warning is logged and earlier results remain.

The translator gets contextual hints for ambiguous expressions, including regional speech. The reviewer checks unfinished clauses and can retry a token-limited model response once with a larger output allowance. Check the Dual report for token_retries and remaining errors. A retry does not guarantee a correction.

For a normal run after testing, return to **Normal / resume**. Prior complete Ultimate speech results from the older consensus pass will be refreshed. Primary speech cache entries can be reused. SRT-only translation skips all audio analysis. See the [contextual translation notes](TEST-1.8.20.md).
