# SubForge 1.8.18 · Windows test guide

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
| Joint sentence review | Off | Off | Off | On with dual review |
| Cross-pass speech recovery | Off | Off | Off | On |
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

## Speech recovery

Select Ultimate Accuracy. The extra unconfirmed pass and Whisper recovery enable the new checks automatically. The first 1.8.18 Ultimate job needs a new speech pass to retain the evidence used by recovery. Earlier caches remain on disk. Finish outstanding batches in their original version.

The recognizer compares Japanese text, timing, confidence and the audio processing methods that produced it. Padded window edges may support a reading but cannot set its timing. Similar wording can raise priority. Automatic additions require an exact normalized match in two timed passes, including an original-audio reading. The score is a heuristic, not a probability. Models can repeat the same mistake. Added lines go to review and are marked speech consensus.

A separate local Silero pass scans amplified sound for gaps. Two short recognition windows recheck selected intervals even if the first attempt fails. The target budget is about one interval per minute with a minimum of eight and maximum of 160, with up to one third reserved for speech lacking a surviving text candidate. This does not limit the other existing audio checks. If the extra detector is unavailable, look for the warning in the Local report. Existing recognition evidence can still be used.

### Replay without a movie

Double-click **Replay Speech.cmd** and select a completed Speech-*.jsonl report, or drag a report onto the launcher. The installed Python environment is required. No movie, models or online services are needed. The report must contain raw evidence and accepted captions. Use a trusted local file. The source is read only.

A new folder beside the report contains decisions.json with proposed additions, reasons and scores, plus proposed.ja.srt when at least one caption qualifies. This SRT contains additions only. Do not use it as a complete subtitle file. Times are on the original movie timeline. Later quiet-gap additions in the English file are outside the scope of speech replay. The optional retry suggestions use only saved evidence. Live detection and recognition can produce different results.

For a live test, choose the MP4, Ultimate Accuracy, Full movie and External SRT. In Cache select Force fresh speech and translation once. Look for Gap voice detection, Targeted speech recovery and Speech consensus in the Local log. Keep the Speech JSONL, Local log, both SRTs and Dual report private.

## Sentence review

Ultimate Accuracy with dual review enabled checks adjacent captions for broken sentences and duplicated clauses. The primary model considers two to five connected captions together. The single-caption reviewer also sees up to two nearby Japanese and English lines on either side. Checks block edits that repeat nearby meaning or remove a recognized prohibition. Local checks protect reading speed, numbers, locked spellings and speaker perspective. The separate reviewer must confirm that one speaker expressed a single thought and that the edit preserves its meaning. If either model fails or the checks reject an edit, the entire original group remains. Heuristics can miss a boundary or a change of speaker.

The original timings of approved groups are retained. Other subtitles use the usual timing controls. There are no additional models or settings. On large jobs the extra model switch and review take time. The Local report shows the sentence review stage and decision counts. Dual JSON includes sentence_review.items with source IDs, original drafts, available proposals and decisions. Local reports can contain private dialogue and paths.

## Names and uncertain speech

Ultimate normalizes a small set of recurring name variants only when the source spelling matches and one English variant has at least two examples and 60% support. Manual spellings take priority. A successful spelling correction or a prevented perspective change alone is informational. Other warnings retain their own priority.

A run of three or more short, identical katakana chant candidates is flagged for review. A recognized spurious English reading of a Japanese chant is withheld as [unclear]. The original draft remains in the review record. Ordinary repeated speech stays in place.

## Export checks

Ultimate preserves open sentence fragments when the Japanese connection and a lower-case English continuation agree, including questions. For jointly approved fragments with a lone word on one side, it searches for a better cut within the original durations, using a 21-character-per-second budget. It keeps the original split if no suitable alternative fits. This step uses no model calls.

The Local report lists punctuation fixes separately from redistributed pairs. After writing a new SRT, SubForge reads it back and compares the text and timestamps to the planned output before any video export. A mismatch fails the job. This checks formatting integrity only. Review the playback to assess translation and timing.

## Validation with a previous run

1. Select the same MP4, External SRT, Ultimate Accuracy and Full movie. Check the model summary and leave Japanese-only off.
2. Under Show advanced settings, open Cache and choose New translation using cached speech. This choice applies once. A missing or incompatible cache runs speech recognition again. Check the Local report for the cache hit and active translator.
3. Run locally. Compare the new English SRT with the previous copy. Check whether each approved group reads smoothly across the cut, with the original speaker and intent. Verify genuine repetitions and separate replies remain intact.
4. Compare the sentence review time and decisions across runs. If a reviewer is unavailable, check the warning and model status before starting a large queue.
