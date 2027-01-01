<img align="right" src="../assets/subforge-small.png" width="80" alt="SubForge">

# SubForge user guide

**SubForge 1.8.22 · Windows x64**

[Installation](INSTALL.md) · [Roadmap](ROADMAP.md) · [Project home](../README.md) · [PDF manual](../SubForge-1.8.22-Guide.pdf)

[Quick workflows](#quick-workflows) · [Main window](#main-window) · [Profiles](#profiles) · [Preview & input](#preview--input) · [Speech](#speech) · [Translation](#translation) · [Quality](#quality) · [Embedding](#embedding) · [Hardcode](#hardcode) · [Cache](#cache) · [Recovery](#recovery) · [Offline replay](#offline-replay) · [Compare](#compare) · [Advanced](#advanced) · [Review edits](#review-edits) · [Files and recovery](#files-and-recovery) · [Classic](#classic)

A **cue** is one timed caption. The main workflow recognizes Japanese from an MP4, cleans the transcript, translates it locally, checks the results and writes English subtitles. A Japanese SRT starts at the text stage. An existing English SRT goes directly to an export or editing tool.

New to SubForge? [Download the public ZIP](https://github.com/EvelK1203/SubForge/archive/refs/heads/main.zip) and follow the [installation guide](INSTALL.md). The [sample Japanese SRT](../TESTS.txt) lets you check translation without sharing or supplying a movie.

## Quick workflows

### First movie or overnight batch

1. Launch **Start.cmd**. If an unfinished queue appears, resume it or decline to return to the settings. Select **Choose movies or Japanese SRTs**. Multi-select the original MP4s. Avoid selecting previously generated copies.
2. For the first run, test one conversation using the intended profile, audio track and output. A two-minute MP4 preview checks speech and translation. Test embedding separately with a full short clip or existing SRT.
3. For unattended runs, choose **Full movie**. Confirm Start and Duration are both zero, **Japanese transcript only** is off, **Diagnostic comparison** is Off, and **Next run only** is Normal / resume.
4. For selectable English in Kodi, choose **Embedded subtitles**, leave **Mark English as the default subtitle track** on, and leave both Japanese output options off unless wanted. Enable **Open progress page when processing starts** on Advanced. No confirmed names are required.
5. Make sure the machine will stay awake, the destination has room and the network share remains accessible. Select **Run locally**, review the preflight report and confirm the start. Keep the console open. One batch uses one set of time and track settings. Group movies separately if their Japanese track numbers differ.
6. Check **Failed**, the console summary and warnings. Play a passage near the beginning, middle and end of a finished video. Verify the exact copy Kodi is opening.
### Which Japanese option do I need?

- **English SRT only** — Choose External SRT. Leave Japanese transcript only and Save Japanese SRT beside the movie off. The cache can stay on.
- **Both languages** — Enable Preview & input → Save Japanese SRT beside the movie. Leave Speech → Japanese transcript only off. A full run saves `Movie.ja.srt` and `Movie.en.srt`.
- **Japanese only** — Enable Speech → Japanese transcript only. The setup warning confirms that English translation and video export will be skipped.


### Pick settings by goal

These are suggested starting points. Only the factory defaults in the reference below describe what a new install selects.

| Goal | Starting point | What to watch |
|---|---|---|
| Economical first pass | Balanced, Large-v3, sensitivity 65, gap 25, cache on | Avoids the second recognizer. Review a quiet scene. |
| Overnight batch | Maximum Accuracy, recovery on, limit Kotoba off, dashboard on | Transcription may run across the whole queue before the first English file appears. |
| Difficult audio | Ultimate Accuracy, enhanced recovery on. Test AI denoising or quiet scanning separately | Compare the same passage before enabling every extra pass. More detected lines can include false positives. |
| Improve English only | Cache → New translation using cached speech, or open the original Japanese SRT | Keep speech settings unchanged for a cache hit. Switch off optional audio checks if you want no re-listening. |
| Compare exact published wording | Cache → Extract exact preview from English SRT | Avoids generating different wording from a shorter context. |

### Existing Japanese or English subtitles

- **Japanese SRT to English** — Choose the Japanese SRT at the top. Use External SRT. Disable Japanese-only and diagnostics. Choose the translator on Translation. Run locally. Audio track, Silero and the speech model do not process an SRT. A matching speech report can still supply confidence information.
- **English SRT to selectable video** — Use Embedding → Embed existing SRT files now. Pick the movie and the full English SRT. No translation runs.
- **English SRT to permanent captions** — Use Hardcode → Preview existing subtitles first. Relaunch, verify settings and select Burn full movie.
- **Text format** — Use UTF-8 SRT, optionally with a byte-order mark. Each block needs a numeric ID, a time line such as `00:00:05,000 --> 00:00:07,500`, and text. Separate blocks by blank lines. End must follow start. Ultimate normalizes overlapping Japanese input automatically. Other profiles require chronological cues without overlaps. See the [context guide](TEST-1.8.20.md).

## Main window

Defaults below assume a clean installation. Normal launches restore output preferences and the saved profile. Preview, Japanese-only, diagnostic and next-run cache options reset. Resumed queues keep their saved configuration. Opening a settings tab does not change the output mode.

| Control | Behaviour |
|---|---|
| Choose movies or Japanese SRTs | Replaces the current selection with one or more files. The count shows how many were chosen. Duplicate paths are processed once. Dropping files onto Start.cmd also preselects them. |
| Translation output | Preselects the corresponding advanced tab. Determines what Run locally does after translation. See the three choices below. |
| Show advanced settings | Expands the settings tabs. Hiding the tabs keeps the current settings active. |
| Processing profile | Automatically applies recognition, translation, recovery, cache and review options. Changing any of those controls displays Custom. Reselect a profile to restore its settings. Output and Japanese sidecar preferences stay independent. The line below it describes the selected profile. Disabled controls become available when the required mode is active. |
| Check setup | Checks the selected inputs, required local models, destinations and output plan. Returns to settings without starting, reserving output names or replacing the saved queue. |
| Run locally | Opens the preflight report. Confirm the start to save normal preferences, close the setup window and start the queue in the console. A new queue can replace the unfinished file list after confirmation. Individual translation checkpoints remain. |
| Cache → Apply reviewed edits to an English SRT | Opens two pickers for a completed English file and replacement JSON. See [Review edits](#review-edits). |
| Open local reports | Opens the current Windows user's report folder in Explorer. See [Files and recovery](#files-and-recovery). |

| Translation output | Result for a full MP4 |
|---|---|
| **External SRT** — default | Creates a separate `Movie.en.srt` beside `Movie.mp4`. The movie stays untouched. |
| **Embedded subtitles** | Writes the English SRT and a new movie with switchable subtitles. Automatic embedding requires a full MP4 with both time fields zero. Preview and Japanese SRT input skip automatic embedding. |
| **Hardcoded MP4** | Writes the English SRT and encodes a new video with permanent English captions. A time range produces a video excerpt. Automatic hardcoding requires MP4 inputs. |

For Kodi, the original and the exported copy may both appear in a scanned folder. Decide which one belongs in the library after checking the result. Turning off Japanese sidecars does not suppress the English SRT.

## Check setup and launch

The settings summary includes model roles, recognition options, audio retry status and the selected output. The rough batch estimate uses selected movie duration, expected recognition work, profile and translation settings or SRT cue counts. It assumes GPU processing and excludes video encoding and transfer time. Reused work, dialogue density and hardware can change results substantially.

Choose at least one MP4 or Japanese SRT. **Check setup** is a dry run. **Run locally** and **Resume unfinished batch** check the actual job again before launch. The separate manual video buttons and Classic use their own checks.

- **Back to settings** or Escape closes the report. No queue starts. For a resumed job the report uses the saved queue settings.
- **Errors** block launch. Check each source, track number, destination, translator and model preparation command. If one file cannot be fixed immediately, select only the working inputs for a new batch.
- **Start batch** confirms a clean run. **Start with warnings** confirms intentional settings such as a preview, diagnostic run or Japanese-only output. Check disk warnings before continuing.
- **Reuse** distinguishes existing English, working Japanese text, a transcript cache, a partial Large-v3 cache and fresh recognition. A checkpoint still needs validation. A fully reusable English result can skip Ollama. SRT inputs skip speech downloads.
- **Disk estimates** include an allowance for text files. Embedded copies use approximately the original size. Hardcoding uses the target percentage and selected duration. Constant quality can exceed the estimate. Allow additional temporary space. Names and free space can change after the check.

SubForge creates, renames and removes a unique temporary probe in each output directory. It queries local model metadata without starting inference. NVIDIA only also tests the encoder on a synthetic frame. These checks cannot verify the language spoken on a track, guarantee available GPU memory or ensure that a share stays connected overnight.

## Profiles

Choose a profile before adjusting individual settings. Selecting it again restores its processing defaults. A change to a preset value shows **Custom**. Open **Show advanced settings** for individual controls. Check output, time range and audio track separately.

Ultimate Accuracy with dual review automatically checks for a sentence split across adjacent captions. The translator can rewrite two to five fragments together and the reviewer can reject the entire change. The Dual report includes the original group, available proposals and decisions under `sentence_review`.

### Preset defaults

| Setting | Fast | Balanced | Maximum Accuracy | Ultimate Accuracy |
|---|---|---|---|---|
| Translator | qwen3:14b | qwen3:14b | qwen3:14b | qwen4:35b-a3b |
| Reviewer | Off | Off | gemma3:12b | gemma3:12b |
| Sensitivity | 50 | 65 | 70 | 70 |
| Minimum gap | 30 s | 25 s | 20 s | 20 s |
| Enhanced recovery | Off | Off | On | On |
| AI denoising and Whisper recovery | Off | Off | Off | On |
| Qwen3 fallback | Off | Off | Off | On |

All four presets enable the speech cache and long gap rescans. The **Translation** tab controls normal jobs. **Compare** has separate model choices. If you see a warning about identical models, select a different secondary reviewer or restore the preset.

### Choosing a profile

| Profile | Recognition on an MP4 | When to use it |
|---|---|---|
| Fast | One selected speech model with configurable detection and gap recovery. Original 1.6.3-style workflow. | Baseline tests and single-model diagnostics. |
| Balanced (default) | One selected model, normalized audio, higher detection sensitivity and additional quiet checks when recovery is enabled. | A practical first pass for a large library. |
| **Maximum Accuracy** | Large-v3 word timing plus Kotoba in separate worker stages. Compares readings and checks shifted windows. Can retry failed workers on CPU. | Compare two recognizers without all Ultimate translation features. |
| Ultimate Accuracy | The same two recognizers with scene-aware translation, extra consistency checks, speaker turns, subtitle layout and optional filtered listening and model review. | Hard passages and detailed review. Extra switches can significantly extend runtime. |

A Japanese SRT bypasses recognition in every profile. Profile-dependent text checks still apply. A Large-v3 fallback warning means the secondary pass did not provide normal coverage. A missing Kotoba installation can stop a fresh dual-model job before recognition starts.

## Preview & input

| Control | Default and effect |
|---|---|
| Start | **0**. Enter minutes, `mm:ss` or `hh:mm:ss`. A bare `75` means 75 minutes. `0:30` means 30 seconds. |
| Duration | **0** runs to the end. Enter a length, not the ending time. Decimal minutes are accepted. Each field supports up to 24 hours and is rounded to seconds. For a full run both values must be zero. |
| 11:00 – 13:00 | Sets Start to 11 minutes and Duration to 2 minutes. |
| 75 – 93 min | Sets Start to 1:15:00 and Duration to 18:00. |
| Full movie | Resets both time fields to zero. Check diagnostics separately. |
| Japanese audio track (MP4 only) | **1**, range 1–99. Count only audio streams, starting at one. Use the same number for all selected MP4s. A commentary or dubbed track will change the transcript. |
| Speech model (MP4 only) | **Whisper Large-v3** is the general model. **Kotoba-Whisper v2.0 (Japanese)** uses the prepared Japanese model. Choose one in Fast or Balanced. Maximum and Ultimate control both automatically. |
| Limit Kotoba to gaps and suspect speech (Maximum / Ultimate) | **Off** checks the whole range with Kotoba. On targets questionable, repeated or recovered speech, plus transcript gaps when recovery is enabled. Reduces second-model work at the cost of less coverage elsewhere. |
| Compare detection at 11:00 – 13:00 | Sets Large-v3, sensitivity 70, gap 20 and the two-minute interval. Selects the Silero comparison and opens Speech. Click Run locally to execute. Reset the diagnostic selector afterward. |
| Save Japanese SRT beside the movie | **Off** keeps the working transcript local. On adds a Japanese sidecar. This setting does not change recognition accuracy. It is independent of embedding a Japanese track. |

Preview SRT timestamps refer to the original timeline. For minutes 75–93, load the preview alongside the original movie and seek to 1:15:00. A hardcoded preview is a separate, shortened video.

## Speech

Silero voice activity detection (VAD) chooses audio likely to contain speech. Gap recovery searches intervals left without captions. A long stretch of silence can be correct.

| Control | Default and effect |
|---|---|
| Sensitivity | **50 / 65 / 70 / 70** by profile, range 0–100. The scale labels 50 standard and 70 sensitive. Higher values can admit softer voices and more background sounds. Try 50 if a quiet scene fills with invented phrases. |
| Bypass Silero VAD (send all audio to Whisper) | **Off**. On submits the selected range in chunks, including silence. Useful for isolating detection problems. It can increase processing and false positives. It does not automatically switch off recovery. |
| Rescan long gaps without VAD | **On**. Looks again at uncaptioned intervals. Turning this off disables the filtered and AI recovery options below. The independent Advanced quiet scan has its own switch. |
| Enhanced audio recovery (Maximum / Ultimate) | **On** when eligible. Tries filtered audio in remaining gaps and looks for supporting evidence. Requires Rescan. This is separate from the Balanced profile. |
| AI denoising in gaps (Ultimate only) | **On** in Ultimate. Requires Rescan and Prepare Ultimate.cmd. Applies GTCRN on CPU to remaining gaps. Can run independently of enhanced audio recovery. |
| Whisper recovery • extra gap pass (Ultimate) | **On** in Ultimate. Requires Rescan. Rechecks long gaps with original, compressed and filtered audio. Works during Japanese-only recognition. See [replay guide](TEST-1.8.22.md). |
| Gap (3–600 s) • filtered and AI recovery | **30 / 25 / 20 / 20 seconds** by profile, integer. Lower values inspect more gaps. Fast uses the chosen threshold. Balanced and dual-profile initial quiet passes can start at the smaller of this value and 5 seconds. Later filtered, AI and Advanced gap checks use the selected duration. |
| Japanese transcript only (no Ollama or embedding) | **Off**. On produces a Japanese SRT from MP4, skips English translation and video export, and does not need Ollama running. The speech models for the selected profile are still needed. |

### Diagnostic comparison

All comparisons require an MP4 and use Fast recognition. They create Japanese reports under `SubtitleReports\Compare-*`. They do not create English translations. Open the comparison folder to see the two Japanese passes and a per-movie comparison text file.

| Choice | Behaviour |
|---|---|
| Off — use settings above | **Default**. Runs the normal pipeline. |
| Silero + recovery vs bypass only | Compares detection with recovery against all-audio recognition with recovery off. Uses the selected speech model. |
| Large-v3 vs Kotoba (both must be installed) | Runs both models separately with the same detection settings. Listen at disagreement points before selecting a preferred workflow. |

## Translation

| Control | Behaviour |
|---|---|
| Primary translator and final judge | Select an installed local Ollama tag or type the exact tag. The initial choice is qwen3:14b. The model must support JSON. |
| Dual review | Available with Maximum and Ultimate. A second model checks selected captions. Suspicious transcripts get a separate source check. |
| Secondary reviewer | Select a different local tag. Both accuracy presets use gemma3:12b. |
| Refresh installed models | Reads local Ollama tags without downloading weights. |
| Fall back from Qwen4 35B to local Qwen3 14B | On in Ultimate. Keep both models installed. Check the Local report for the actual translator used if available memory is low. |

## Quality

A text review uses the transcript and surrounding lines. Only the audio options revisit the recording. A flag is a reason to inspect a line, not a count of proven errors.

| Control | Default and effect |
|---|---|
| Recheck suspicious audio (Ultimate MP4, even with cache) | **On in Ultimate**. Reopens selected MP4 passages with Large-v3, including possible speaker changes, unusual quantities and weak conflicts. Additional evidence can change the text used for translation. The saved Japanese file and base cache remain intact. |
| Recheck uncertain and fast lines | **On except Fast**. Gives the translation model a second look at uncertain, suspicious or overly dense lines using surrounding text. This adds model calls. |
| Review recovered speech with translation model | **On except Fast**. Reviews recovered cues using available recognition evidence. A supplied Japanese SRT must match a saved speech report for recovery-specific evidence. |
| Detect names and normalize spelling | **On**. Infers recurring names and applies consistent spellings. Confirmed per-input spellings take precedence. Leave the manual list empty for hands-off runs. |
| Extend fast lines into available pauses | **On**. For dense captions, allows up to 1.2 seconds of additional display time within available space. Keeps the start, respects the time limit and leaves space before the next cue. |
| Dialogue only (skip likely nonverbal sounds) | **Off**. Filters likely nonverbal utterances. Short genuine replies may also disappear. Compare on a sample first. |
| Save flagged text for optional review | **On**. Writes a review sidecar when there are flags. New Ultimate translations also write separate Review and Info reports. Turning it off does not disable normal logs. |
| Movie names and audio limits → Advanced | Opens the Advanced tab. Individual movie names are optional. |
| Reset all settings | Restores default values across the main settings, including output, profile and preview fields. Check the one-run cache action and per-input names separately. Run normally to persist the restored settings. Does not erase files or caches. |

## Embedding

Embedding copies the picture and audio without re-encoding the video. Existing subtitle streams are retained. Start with the original movie to avoid duplicate tracks.

| Control | Default and effect |
|---|---|
| Use MKV with SRT for Kodi (off = MP4) | **Off** creates `Movie.subtitled.mp4` with MP4 timed text. On produces `Movie.subtitled.mkv` with SubRip text. Existing MP4 timed text is converted when making MKV. Ancillary data tracks may be omitted. |
| Include Japanese subtitles too | **Off**. On adds a selectable Japanese track. An automatic job can use its working transcript without a separate Japanese sidecar. Manual embedding asks for a Japanese SRT. |
| Mark English as the default subtitle track | **On**. Sets the added English stream as default and removes existing subtitle default flags. A player can still have subtitle display turned off. |
| Open output folder when finished | **On**. Opens the destination in Explorer after processing. Applies to SRT jobs too. Disable if many folders will open overnight. |
| Embed existing SRT files now | Select the original MP4, full English SRT and, if requested, full Japanese SRT. Uses the format and default-track settings. Does not translate. |
| Check embedded tracks | Opens an MP4 or MKV, displays detected streams, language, codec and available caption checks, then saves a Tracks report. Use the exact file opened by your player. |
| Copy embedded MP4 tracks to MKV | Pick an already subtitled MP4. Copies its streams to a new MKV and converts MP4 timed text. Requires an embedded track. No external SRT or translation needed. |

**Playback check.** Open the new copy and select English in the player. On the tested Fire TV Kodi setup, subtitles also had to be enabled during playback and saved as the default. In the tested Windows VLC setup, `eng` under preferred subtitle language enabled automatic selection. If an English stream exists but nothing appears, seek to a known cue before re-encoding.

## Hardcode

Hardcoding permanently draws white Arial captions with a black outline into a new SDR H.264 MP4. The copy contains no switchable subtitle streams. The source remains unchanged. HDR detection stops the job. Choose embedding to preserve HDR. Full movies keep AAC audio where possible and convert other audio to AAC.

| Control | Default and effect |
|---|---|
| Video encoder | **Auto (NVENC first)** tries NVIDIA hardware, with CPU fallback for unavailable NVENC or recognized NVENC errors. **CPU (x264)** uses software and two passes for size targeting. **NVIDIA only** stops if NVENC cannot be used. |
| File size target | **Near original (110%)** by default. See the table below. The estimate adds the sizes of selected MP4s and assumes full movies. |
| Custom size (%) | Shown for Custom. **110**, range 10–500. The percentage applies to the whole original file. Audio and container overhead reduce the available video budget. |
| Video quality | Shown for Constant quality. **High** uses 18, **Balanced** uses 21 and **Smaller file** uses 24. These are encoder quality values. Lower numbers generally use more space. |
| White Arial size at 1080p | **68**, range 32–110. Controls text size on a 1080p reference canvas, scaled to the picture. |
| Black outline at 1080p | **4**, range 1–10. Increase for bright or busy scenes. |
| Distance from bottom (%) | **5**, range 1–40. Increase to move captions up. Inspect two-line dialogue for obstruction. |

### Existing English subtitles  •  no translation

These manual tools use their own file pickers. The selected translation output at the top does not start a translation when you click them.

| Control | Effect |
|---|---|
| Read embedded English from the MP4 (skip SRT picker) | **Off**. For the two manual tools, enable to extract exactly one English text stream tagged `eng` or `en`. If there are none or several, uncheck it and provide an English SRT. |
| Preview existing subtitles | Pick the MP4 and, unless reading the embedded track, the SRT. Uses Preview & input. A zero start begins about half a second before the first cue and zero duration gives 15 seconds for this tool. |
| Burn full movie | Pick the MP4 and subtitle source. Ignores the preview range. With a size target, confirm the estimate before proceeding. No translation runs. |

### Size targets

| File size target | Approximate result for a 1.3 GB movie | Use |
|---|---|---|
| Near original (110%) | 1.43 GB | A little extra space for re-encoding. |
| Match original (100%) | 1.30 GB | Keep the library footprint close to the original. |
| Reduced (80%) | 1.04 GB | Save space with a greater risk of compression artifacts. |
| Enhanced (125%) | 1.63 GB | Allow a larger video budget. This does not restore missing detail. |
| Custom | Original size × chosen percentage ÷ 100 | Choose a specific budget. Increase it if audio leaves too little for video. |
| Constant quality | No fixed size | Allows bitrate to vary with scene detail. A highly compressed original can become much larger. |

For close size control, try **CPU (x264) + Match original**. Results are estimates. Matching file sizes cannot guarantee matching picture quality. Verify a short sample before committing a whole batch.

## Cache

There are three separate kinds of reuse. A **completed English SRT** can skip translation. A **Japanese speech cache** can skip transcription. A **checkpoint** resumes a partially completed translation. Turning off a cache does not delete existing outputs.

| Control | Default and effect |
|---|---|
| Keep Japanese transcripts locally for reuse | **On**. Reads and saves Japanese transcripts, eligible primary recognition results and quiet gap checks. Off bypasses cache use without clearing prior files. This is independent of saving a Japanese SRT beside a movie. |
| Manage cached transcripts | Opens the Japanese transcript cache. Inspect Movie, Profile, Start / duration (s) and KB. A primary entry represents the first recognition stage. An AI label identifies an AI-enabled result. |
| Remove selected transcripts | Select one or several rows in the manager and confirm removal. Deletes only those cache entries. Movies, subtitle outputs, reports and the separate quiet-scan cache remain. |
| Next run only | Picks one of the three behaviours below. Returns to Normal / resume on a new launch. An unfinished batch restores its own saved configuration. |
| Extract exact preview from English SRT | Set Start and a **positive** Duration first. Select the completed English file. Writes an `.excerpt-START-DURATION.srt` next to it. Preserves wording and original timeline, clips crossing cues to the requested interval and renumbers them. |
| Resume unfinished batch | Restores remaining paths and saved settings after confirmation. Use this after an interruption. Starting without files also offers resume when a saved queue exists. |

| Next run only | What happens |
|---|---|
| **Normal / resume** | Reuses matching finished subtitles or resumes saved work. If you expected a different translation, check for a reuse message. |
| New translation using cached speech | Requests a separate new English result. Reuses matching speech when available, otherwise transcribes. Use this for experiments with text review or names. |
| Force fresh speech and translation | Requests a separate result and bypasses stored recognition and quiet-gap results. Use for a clean MP4 comparison. A Japanese SRT still has no audio to transcribe. |

Cache keys include the input path, size, modification time, audio track, speech settings, model and time range. A compatible full transcript can supply a preview. Moving a file or changing detection settings can cause a miss. A **Large-v3 cache hit** can still be followed by Kotoba. Optional audio rechecks can run even when the transcript was reused. A completed English output reused as-is skips those translation-stage checks.

## Recovery

Open **Show advanced settings → Recovery**. The Ultimate preset enables these checks. A Japanese SRT skips all audio checks.

| Option | Effect |
|---|---|
| Confirm word timing across three matching readings | Uses timing agreement to assess a possible missing line. |
| Short phrases during Whisper recovery | Allows brief speech candidates to be checked in gaps. Listen to quiet passages if extra captions appear. |
| Save unconfirmed speech separately in reports | Keeps uncertain candidates available for review without adding them to the main transcript. |
| Recheck unresolved translations against MP4 audio | Revisits difficult passages after translation. The original MP4 must remain available. |
| Recheck unconfirmed speech twice | Checks two differently padded audio windows during fresh recognition. Requires Ultimate, gap rescanning and Whisper recovery. |
| Reconcile variant spellings in repeated names | Checks for inconsistent spellings of recurring names in English. |
| Retry placeholders and untranslated Japanese | Gives incomplete English lines another translation attempt. |

## Offline replay

Use replay to reassess existing speech evidence without processing the movie again. If a conversation was never captured, run fresh recognition on the original audio.

1. Click **Open local reports** and locate the completed `Speech-*.jsonl` for the Ultimate run. Launch **Replay Speech.cmd** from the application folder and select the report.
2. Open the new numbered folder beside the report. **combined.ja.srt** contains the accepted captions plus supported additions. **proposed.ja.srt** appears only when there are additions and contains just those lines. **decisions.json** records the evidence.
3. For a complete translation, select **only combined.ja.srt** in **Start.cmd**. Choose **Ultimate Accuracy**, **External SRT**, **Full movie** and **Cache → New translation using cached speech**. Turn **Japanese transcript only** off. Check setup and run locally.
4. Compare the English results by timestamp. Added captions can change the line numbers. Keep the original SRT for comparison.

Replay reads saved recognition attempts. It cannot listen again. Older reports may have fewer readings. A decision marked `verify` stays out of the replay transcript. Fresh movie processing can check uncertain readings against additional audio windows.




## Compare

Choose a Japanese SRT and optional English reference, refresh the local model list, select the desired models and click **Run comparison**. Choose **Review pairs A/B only (Gemma)** for the two recommended combinations, **All review pairs A/B/C** to include Qwen3.5, or **Selected individual models** for single-model tests. The tab processes the entire SRT independently of the main queue. Pair A uses Qwen3 with Gemma, B uses Qwen4 with Gemma and C uses Qwen4 with Qwen3.5.

Use **Fresh benchmark** to ignore previous timings and checkpoints. The three checkboxes control repeated name spellings, checks for untranslated text or placeholders, and memory monitoring. Open **Comparison.html** for a side-by-side review and **Performance.json** for timing and failures.

## Advanced

| Control | Default and effect |
|---|---|
| Confirmed names for this input | Select one of the chosen inputs by number and filename. The field below applies only to that input. The selection does not limit which files will run. |
| Japanese=English pairs separated by ; | **Blank**. Example `ユナ=Yuna;太郎=Taro`. Each pair needs both sides. Names save on switching inputs or running. Clear the field and switch or run to forget that input's list. Moving or replacing a file can change its identity. |
| Suspicious audio limit per movie (0 = unlimited) | **0 in Ultimate**. Enter a nonnegative integer. Applies to Quality → Recheck suspicious audio for Ultimate MP4 translation. It does not cap quiet-gap windows. A large number can extend processing considerably. |
| Listen for quiet speech in gaps (extra processing) | **On in Ultimate**. Ultimate MP4 translation only. Uses Speech → Gap to look for missing dialogue in eligible intervals, even with cached Japanese text. Ranks activity, can retry with gain or spectral filtering and can reuse successful empty checks. Separate from rechecking existing suspicious cues. |
| Open progress page when processing starts | **Off**. Automatically opens the local batch HTML file in your default browser. It also works outside Ultimate. It does not start a web server or upload the queue. |
| Open latest batch progress | Opens the newest batch HTML report already on disk, including a finished or interrupted run. Check the Updated time and filenames. |
| Clear quiet scan cache | After confirmation, removes saved quiet-gap checks for all titles. Japanese transcripts and outputs remain intact. Use when you specifically want the quiet checks repeated. |

### Read the live dashboard

The application writes a local HTML page and matching JSON for normal batch processing even if auto-open is off. It transcribes pending movies first and then processes translations and exports. The page refreshes approximately every 15 seconds while work remains. Long-running stages can update about every 20 seconds. Closing the browser leaves the console running.

| Display | Meaning |
|---|---|
| Updated / Elapsed | Last local snapshot and total wall time. A stopped process can leave a visible snapshot. Check the console if the timestamp stops changing. |
| Completed / Failed | Successful jobs versus total, with failures counted separately. A finished page can include failures. |
| Estimated finish | Begins as Estimating. The estimate uses completed new translations in this run, excluding failures and reused English results. Short and long movies or different export types can skew it. The console can show a separate speech or review-pass ETA. |
| File and stage times / Status | Shows queued work, speech processing, the active stage, OK or FAILED. Read warnings and errors beneath filenames. |
| Cues / Time | Available quality cue counts and accumulated stage time. A dash can mean the job has no quality count, including reused results. |

## Review edits

1. Open the generated English SRT and its matching review file. In Ultimate, check high-priority items first. Listen at the timestamp before changing the wording.
2. Create a UTF-8 JSON file containing just the replacements. Use quoted **English output cue numbers** from that exact SRT. A Dual report's source IDs can differ after filtering or splitting.
3. Choose **Apply reviewed edits to an English SRT**, then the original English file and the replacement JSON. A full review report is not a replacement file.
4. Inspect the new `Movie.en.edited.srt`. This operation keeps cue timing, rewraps lines and leaves the original intact. If that output name already exists, move or rename the older edited copy first.

```json
{
  "7": "Are you ready?",
  "12": "I'll be there in a minute."
}
```

Use positive cue numbers in range and nonempty single-line strings of up to 500 characters. No timing arrows or control characters. Use sequentially numbered generated files because the editor addresses cue positions. Do not reuse an old ID list after retranslating. Re-embed or burn the edited SRT separately if the video should change.

For public bug reports, use the [reporting checklist](INSTALL.md#reporting-a-problem). For optional external review, share only the entries you choose after removing private details. SubForge does not send them automatically. All routine review can stay local.

## Files and recovery

### Beside the input

| Example | Contents |
|---|---|
| `Movie.en.srt` | English subtitles. The movie stem is retained with an English language suffix. Input `Movie.jp.srt` or `Movie.ja.srt` normally produces the same English basename. |
| `Movie.ja.srt` | Optional Japanese transcript or Japanese-only output. It precedes later translation filters. Counts may differ from English. |
| `Movie.review.json` | Optional flagged text for that result. Absent when no flags were generated. |
| `Movie.preview-4500-1080.en.srt` | 75–93 minute translation preview. Numbers are start and duration in seconds. A zero duration with a nonzero start uses `end`. |
| `Movie.subtitled.mp4`, `Movie.subtitled.mkv` | New copies containing selectable tracks. |
| `Movie.hardsub.mp4`, `Movie.hardsub.preview-60-75.mp4` | Permanent captions. The manual video preview suffix uses start and **end** seconds. |

Names already in use can lead to `.v15`, `.v15-2` and similar subtitle suffixes, or `-2` on movie copies. These are collision protections. The suffix does not identify the application version. Use the saved path in the console when several results exist.

### Reports and private storage

Paste `%LOCALAPPDATA%\EvelK\SubtitleReports` into Explorer or use **Open local reports**. Logs can include filenames, paths, dialogue and errors. The files available depend on the job.

| Report | When to read it |
|---|---|
| `Local-*.txt` | Main run settings, stage activity, saved paths, retries, warnings, SUMMARY lines, batch results and tracebacks. Start here. |
| `Batch-*.html` and `Batch-*.json` | Local progress page and its machine-readable snapshot for normal processing. |
| `Speech-*.jsonl` | A fresh recognition pass. Each line is a JSON event. A cached run, reused output or SRT translation may create no new speech log. |
| `Speech-*.recovered.ja.srt` | Recovery-only Japanese cues when extra speech was found and Japanese output or diagnostics were requested. |
| `Compare-*` | Diagnostic Japanese tracks and comparison text. Look here instead of beside the source. |
| `Review-*.json` and `Info-*.json` | New Ultimate translation with review export enabled. Review holds actionable flags. Info contains lower-priority observations. |
| `Dual-*.json` | New dual-review translation audit. Check whether Ultimate, dual review and both required models were used. Reused English output does not generate a new audit. |
| `Tracks-*.txt` | Manual embedded-track inspection. |
| `Run-*.txt` | Classic launcher log. |

Under `%LOCALAPPDATA%\EvelK`, preferences live in `subtitles1814.json`. Other folders include `SpeechCache18` for transcripts, `GapCache188` for quiet checks, `MovieNames186` for per-input spellings, `Glossary182` for inferred names, `Working15` for working transcripts, and `Progress15` for checkpoints and backups. The output-name index lives in `SubtitleReports\Jobs15`. Keep `Unfinished18.json` for queue recovery. Leave these in place during a job.

### After an interruption or failed batch

1. Record the last successful filename and read the newest Local report. Check the batch status for each file. A failure in video export can leave a usable English SRT.
2. If a mapped drive disappeared, restore access using the same drive letter. Verify available space and write permissions. Look in `%LOCALAPPDATA%\EvelK\RecoveredOutputs` for a locally saved subtitle if the requested destination failed. This fallback does not guarantee a recovered video.
3. Reopen **Start.cmd** and accept **Resume unfinished batch**. The prompt uses the saved options. Confirm the batch in the preflight window. Avoid replacing the queue with a new one until you decide what to do with pending jobs.
4. If the queue is missing, select the original inputs with the same settings and Normal / resume. Matching checkpoints can resume translation. A changed source, profile, model or time range may create a different job.
5. If only embedding or hardcoding failed, use the existing English file with the manual export buttons. Verify the new copy before cleaning up anything.

| Message or symptom | What to do |
|---|---|
| Retry needed / Translation token limit | Smaller retry groups are expected when a response is too long. Check Text after retries, Drafts kept after review errors and Still unclear in the final log. Examine unresolved cues before rerunning an entire movie. |
| Still working or no English SRT yet | Check the dashboard timestamp and console. Loading large models and completing the speech stage across the queue can take time. A heartbeat alone cannot prove a model is advancing. |
| No retained dialogue | Check the track, interval and filter settings. Listen to the source first. Compare detection only on a passage that contains speech. |
| Too much repeated text in silence | Try lower sensitivity, leave bypass off and compare a short interval with recovery changes made one at a time. |
| Existing result returned immediately | Select New translation using cached speech for a new English pass. Choose Force fresh speech and translation to rerun recognition too. |
| Unexpected exit or WinError 5 | Check the latest Local and Speech logs, folder access, open files and share availability. Keep the original checkpoint files. Resume after resolving the underlying problem. |

## Classic

**Classic.cmd** opens the older direct Whisper interface. It translates MP4 audio directly with Large-v3. It uses neither Ollama review nor the main application's profiles, video exporter or live dashboard.

| Control | Default and effect |
|---|---|
| Choose MP4 files / Choose a folder | Select individual MP4s or a folder. A new selection replaces the prior one. |
| Also create Japanese subtitles (second pass) | **Off**. Runs an additional Japanese transcription for missing Japanese output. |
| Include subfolders | **Off**. Recursively scans the chosen folder for MP4s. Avoid folders containing generated video copies unless you want those processed too. |
| Force CPU processing (slower) | **Off** selects an available CUDA device automatically. On requests CPU INT8. |
| Comparison copy (.classic13) — keep previous subtitles | **Off**. On adds `.classic13` to outputs. Existing matching files are skipped. |
| Sensitive speech detection for quiet dialogue | **Off**. On admits quieter audio and can admit more noise. |
| Preview minutes (0 = full movie) | **0**. Enter decimal minutes up to 1440. Positive previews start at the beginning and use a `.previewNs` suffix where N is seconds. |
| Maximum seconds per subtitle (0 = unlimited) | **8**, range 0–30 seconds. Caps caption display time during cleanup. |
| Open run reports | Opens the local reports folder containing the Classic text logs. |
| Japanese audio track number (1 = first audio track) | **1**, range 1–99. Counts audio tracks only. |
| Create subtitles | Starts pending work in the console. For regular full jobs, an existing `.srt` can also suppress English output and `.jp.srt` can suppress Japanese output. |

[Installation guide](INSTALL.md) · [Roadmap](ROADMAP.md)


## License and redistribution

Copyright © 2026 EvelK. You can use, modify and share SubForge for noncommercial purposes under the [PolyForm Noncommercial License 1.0.0](../LICENSE). When distributing copies, include the terms or their official URL and pass along the [required notice](../NOTICE). Keep [third-party licenses and notices](../THIRD_PARTY_NOTICES.md) with the components they cover. See [Contributing](../CONTRIBUTING.md) for community changes.
