# SubForge 1.8.11 · Windows test guide

Extract this entire ZIP into a new folder and launch Start.cmd. Keep 1.8.10 for comparisons. This build imports your previous preferences once, then saves its own settings. Models and the unfinished queue are shared. Finish a running queue before switching versions. No new dependency is required for an existing Ultimate setup.

## 1 · Test whispered speech with the original MP4

Choose External SRT and Ultimate Accuracy. For a repeatable test use the same audio track and settings for both passes.

| Tab | Selection |
|---|---|
| Preview & input | Start 69:13, duration 9:16. Leave Limit Kotoba off. |
| Speech | Sensitivity 70, gap 20, bypass off, Rescan long gaps on, Enhanced audio recovery on, AI denoising on, Whisper recovery on, Japanese transcript only on. Leave Diagnostic comparison off. |
| Recovery | Keep the first three checkboxes on. The other controls affect translation only. |
| Cache | Force fresh speech and translation for this run. This bypasses cached results. |

Click Check setup, then Run locally. The Japanese-only and preview warnings are expected. Check the movie folder for a preview ending in .ja.srt. The preview uses the movie clock. For the control, repeat on a section you have listened to and know contains no speech. Do not assume all quiet passages are silent.

**Open local reports** shows the Local log and Speech JSONL. Search for “word timing corroborated”, “whisper summary” and “Whisper review only”. Check any new line by ear. A successful preview with no confirmed speech can finish without a Japanese SRT.

- Speech-*.whisper.ja.srt contains just the additions from timing confirmation and the extra pass. It appears only when there are additions.
- Speech-*.unconfirmed.ja.srt contains plausible alternatives for listening. It is separate from the movie, translation and embedded captions. It is omitted when no candidates qualify.
- Cached final transcripts skip fresh speech diagnostics. Use a fresh run when comparing switches.

### Recovery controls

The first three controls require Ultimate, Rescan long gaps and Whisper recovery. All three default on within that workflow.

- **Confirm word timing across three matching readings** keeps the word-aligned time when a Large-v3 reading and two distinct Kotoba windows agree on text and closely match its ending. The Kotoba windows can begin earlier. Confidence, duration and overlap limits still apply. Two passes of Kotoba are correlated.
- **Short phrases during Whisper recovery** allows two- or three-character candidates with stronger word confidence and matching original and processed audio. Stock phrases and loops remain filtered.
- **Save unconfirmed speech separately in reports** writes the optional listening file. Disabling it does not change accepted lines.
- **Recheck unresolved translations against MP4 audio** defaults off. During Ultimate MP4 translation it checks unresolved cues using two audio windows and the Advanced audio limit. Only matching readings that pass safeguards qualify for translation and a verification request. Changes are marked for review. This requires Large-v3 even when speech is cached. It does not operate in Japanese-only or SRT comparison mode.
- **Reconcile variant spellings in repeated names** defaults on. It harmonizes common Japanese character variants in repeated forms of address, for example 髙橋 and 高橋. It respects confirmed spellings and leaves the source file untouched. Different surnames with similar sounds stay distinct. Use Advanced for confirmed aliases.
- **Retry placeholders and untranslated Japanese** defaults on. Checks Ultimate English drafts, retries suspicious text and marks unresolved defects as [unclear]. Review flags retain the original wording.

## 2 · Compare the three translator and reviewer combinations

Close unneeded applications before the first model starts. Start local Ollama. Use the same full Japanese SRT for all three runs and, optionally, a cleaned English reference with matching movie times. The reference is used for reporting only.

1. Open Compare and choose Japanese SRT and English reference.
2. Click Refresh installed models. Enable **Run all three review pairs A/B/C instead of selection**. This overrides the single-model selection.
3. Leave name reconciliation, text checks and monitoring enabled. Check **Fresh benchmark** for the initial run. To resume an interrupted test, clear Fresh benchmark and keep the same file and settings.
4. Click **Run comparison** in that tab. Leave the console open. Avoid running a regular batch at the same time.

| Run | Translator and final judge | Independent reviewer |
|---|---|---|
| A | qwen3:14b | gemma3:12b |
| B | qwen4:35b-a3b | gemma3:12b |
| C | qwen4:35b-a3b | qwen3.5:9b |

The Qwen4 latest tag is also recognized when the explicit tag is unavailable. Verify model digests in Performance.json before comparing runs. The reviewer sees selected risky cues. The translator judges proposed changes. A missing reviewer or failed review is reported. A comparison reruns the primary for each pair and uses separate checkpoints. Single-model testing remains available with the pair option off.

Open the new timestamped folder beside your Japanese SRT under its .comparison directory. Keep the entire folder for review. Reports contain filenames and dialogue.

- Comparison.html displays timed text and whole-machine memory samples. Time overlap and shared words cannot establish accuracy.
- Performance.json includes baseline, sampled peak, peak above baseline, after-unload usage, sample history, model switches, initial load and final unload times. Values are in MiB. The GPU number sums usage on visible NVIDIA GPUs. Initial load may be warm. A decrease in background usage can hide model growth. Monitoring can be switched off.
- Quality.json and the per-pair audit files show retries, review decisions and unresolved cues. Inspect the selected and changed counts. A low flag count alone does not indicate a better translation.
- Comparison.log and Inputs.json include settings, input identities and progress.

## 3 · Pilot batch after review

Select the winning primary on Cache and the reviewer on Quality. Enable Dual review and Ultimate Accuracy. Use three to five new movies. Reset Start and Duration to zero, disable Japanese transcript only, select Normal / resume and disable Save Japanese SRT beside the movie for English-only folders. Enable the MP4 audio retry on Recovery to test that option. Check setup and confirm the first output before leaving the queue unattended. Keep the Batch JSON and Local report. Check false positives on quiet passages and whether all outputs are present before scaling up.
