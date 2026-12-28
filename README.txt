SubForge 1.8.9 | Windows x64 | EvelK

Extract all files together into a new folder and run Start.cmd.
Keep existing models and %LOCALAPPDATA%\EvelK data. No new dependencies.
Read docs/INSTALL.md and docs/USER-GUIDE.md for the current instructions.

Use Check setup after choosing your files. Run locally checks again.
Confirm Start batch or Start with warnings before leaving the computer.
Errors must be fixed before launch. A preview warning is normal for a test.
The dashboard remains under Advanced.

Earlier release notes follow. Some historical defaults and filenames differ.

EvelK Local Subtitles 1.8.8 | Windows x64

Extract all files into a fresh folder and run Start.cmd. Keep the existing
runtime, model downloads and cache. No new Python packages are required.
Use the entire package, including the new support modules. Finish older
in-progress jobs in their original folder. Existing Japanese caches and
per-movie spellings are retained. Blank confirmed names are fine for batches.

CHANGES IN 1.8.8

On Advanced, Open progress page when processing starts opens a local HTML
file in your default browser. It is off by default. You can also use Open
latest batch progress or open Batch-*.html in your local reports folder.
The matching JSON is intended for automation. These files contain filenames,
status, durations and possible error messages. They stay on this PC.
The page refreshes every 15 seconds while pending. The app updates it at
stage boundaries and roughly every 20 seconds during long stages. If the
app exits unexpectedly the file keeps its last snapshot. Check Updated.

The app transcribes pending movies first. The console estimates the time
left in that phase separately. After the first successful new translation,
the progress page estimates the batch finish from average processing time
for completed files. Reused English files and failed jobs are excluded.
Durations are estimates. Different movie lengths and export modes affect
them. Failed jobs remain in the existing resume queue where applicable.

Ultimate MP4 translation still offers Listen for quiet speech in gaps on
Advanced. It defaults off. When enabled, the worker reads nearby ranges
together, ranks windows within each group and skips low-activity ranges.
It uses a speech detector where available. A gain-adjusted pass can end
early. Strongly varying audio may get a separate spectral pass that reduces
loud peaks. This is not individual speaker separation. Short replies and
masked speech can still be missed. A match in two timed readings from the
same model is required. Review new lines against the recording.

Keep Japanese transcripts locally for reuse on Cache also enables the gap
cache. It stores quiet-window results, including empty results, under
%LOCALAPPDATA%\EvelK\GapCache188. Keys depend on path, file size, modified
time, audio track, algorithm and window boundaries. Failed windows are
retried. Force fresh speech and translation bypasses previous results.
Clear quiet scan cache on Advanced removes the gap cache for all titles
and leaves Japanese transcripts intact. Rechecking suspicious existing
cues is separate and still runs when enabled. The gap cache stores text
and timing, not audio. The 1.8.7 movie selection fix is included.

CHANGES IN 1.8.6
Select your MP4 or SRT first. The Advanced tab has a selector for every
input in a batch. Set confirmed spellings per input. Switching the title
in the list or starting the run saves the current field. Clear the field
and switch titles or run to forget a list. The old shared names field
is ignored. Resuming an older queue uses saved per-input names only.
Local lists live in %LOCALAPPDATA%\EvelK\MovieNames186 and are keyed by
path, size and last modification time. A renamed file, replacement or
separate Japanese SRT may need its own entries. No names ship preloaded.

Ultimate can correct a single known name substituted for another when
the Japanese target identifies exactly one confirmed name. Check the
name_before field in Review. The app cannot establish speaker identity.
Likely rhetorical Japanese endings get a softer check. This does not
verify translation accuracy. A failed long translation can receive an
English-only shortening retry before the existing two-line fallback.

Under Quality, enable Recheck suspicious audio. Set its per-movie limit
on Advanced. The default is 60. Set 0 to scan all eligible existing cues.
The optional Listen for quiet speech in gaps setting runs separately.
It defaults off. It uses the Speech gap threshold and scans gaps within
the requested range, up to the last timed subtitle for an unbounded run.
It checks the original and a gain-adjusted reading with local Large-v3.
Only matching, time-aligned Japanese text that passes filters is added.
Review the results, as two passes can agree on a mistake. The original
Japanese cache and Japanese sidecar are unchanged. New lines are visible
in English and flagged in Review. Both features are for Ultimate MP4
translation and use the selected audio track even with cached speech.
An empty transcript cannot supply a normal cached preview. Include
existing dialogue on both sides of a gap. Scanning long gaps adds time.
The batch summary counts names, quiet recoveries and rhetorical tags.

PREVIOUS CHANGES IN 1.8.5
Ultimate screens changes in speaker and ownership during revision. A
blocked change preserves the draft for review. This cannot establish the
speaker when Japanese omits the subject. Scene terms for the chaser in
tag and one-way mirrors are checked again at output. Check flagged terms
against the audio, especially jokes and literal uses.

Long captions receive a concise retry. When still too long, the app
displays successive captions inside the original display interval. These
internal boundaries use text length, not word timestamps. Very short
intervals may keep wider lines and get flagged. Output IDs can change.
Use source_id and source_start to match split captions with the audit.

For more consistent translations Ultimate uses local cue IDs, a fixed
sampling seed and time-aligned batches. New translations can still differ
with context. For identical wording choose Start and Duration, then Cache
> Extract exact preview from English SRT. Choose an existing English SRT.
It saves a separate excerpt beside it on the movie clock without running
the models. Only cues crossing a preview boundary have clipped timings.

With review export enabled, the original combined .review.json remains
beside the SRT. Open local reports to find Review-*.json (high and review)
and Info-*.json (informational) with matching timestamps. Quality counts
describe output captions and checks. They are not accuracy estimates.
The batch log includes speed flags, width exceptions, source cues split,
shortenings, speaker changes blocked and scene terms corrected.

PREVIOUS CHANGES IN 1.8.4
Ultimate retains the input Japanese subtitle and speech cache. With
Recheck suspicious audio on, two matching Large-v3 windows may supply a
different reading for translation only. They are related observations from
one model. For a possible two-speaker exchange, similar readings that
agree at both ends can supply the longer reading after alignment checks.
For a disputed large quantity the windows must match, the speech models
must disagree, and other checks must pass. If an unsupported digit-based
quantity returns after retries, the caption is marked [unclear]. The
rejected draft remains available in the review JSON. Check against audio.

Review JSON recognition fields original_ja and translation_ja record
substitutions. reading_decision explains selection or rejection. The ja
field is the translation input. The dual audit adds evidence, source times
and focused decisions. New checks may increase flags or review time.

The app identifies likely question and reply boundaries before translation.
The final SRT keeps a shared timestamp for both turns. Scene hints cover
one-way mirrors and the role of the chaser in tag. Tag context expires
after five minutes or a gap over 30 seconds (60 for pursuit wording).
These targeted language rules do not provide general speaker identification.
A focused retry can request the words surrounding one missing glossary
name. Unresolved names remain flagged. All inference stays local.

PREVIOUS CHANGES IN 1.8.3
Ultimate flags unusual counts, repeated phrases and weak conflicting
speech. A flag requests a listening check. It does not prove an error.
The initial translator can retry missing names, mistranslated terms and
two-speaker cues. It requests separate question and reply fields and checks
the candidate against adjacent lines. Look for Focused review in the Local
report and focused entries in the Dual audit. Verify flagged names manually.

Under Quality, Recheck suspicious audio is optional and starts off. It reads
the selected MP4 track even on a speech cache hit. By default up to 60 selected cues
per movie get two short, differently padded Large-v3 passes. The isolated
worker needs the existing local model and can add load time. It uses CPU
when CUDA is unavailable. A failure leaves the original text available.
Both readings use the same model and may both be wrong.
Review JSON recognition entries can include audio_windows and audio_consensus.
The source SRT and speech cache stay unchanged. Japanese-only jobs and SRT
inputs skip this extra audio step. No additional Speech JSONL is expected
on a cache hit. A new translation reruns the optional audio checks.

The initial translation uses scene context. In Dual review Gemma sees only
the target and spellings. Qwen sees up to two nearby Japanese lines on
each side inside scene boundaries plus relevant vocabulary hints. New text
is checked for neighboring dialogue.
Gemma gets one retry for duplicate, malformed or overlong suggestions.
Qwen must identify a material correction. A failed check keeps the draft.
The dual audit counts regenerated suggestions and duplicate blocks.

With automatic names enabled, Ultimate shares the first successful name
scan across models for identical timed input and confirmed names. Only
terms with Japanese honorifics become automatic hints. Check inferred full
names against the audio. Confirmed spellings take priority. To reset shared
hints, close the app, remove the relevant JSON file in
%LOCALAPPDATA%\EvelK\Glossary182 and start a new translation.
The Local report shows the first 12 characters of the glossary filename.
Disable automatic names for manual spellings only.

ULTIMATE ACCURACY
Quality > Dual review is optional and starts off. Enabling it selects
qwen3:14b as the primary translator. The reviewer is gemma3:12b. Both
must be installed in local Ollama. Check with ollama list. If needed,
install the missing model with ollama pull gemma3:12b or ollama pull qwen3:14b
while online. There is no automatic download during translation.

Qwen translates and performs the enabled ordinary checks. The app selects
cues with uncertain recognition, difficult wording, possible lost negatives,
speaker changes, missing confirmed names and other risks. It unloads Qwen
and asks Gemma for an independent translation of those cues using only the
target Japanese and matching spellings. Unclear, low-confidence and malformed alternatives are rejected.
Guard checks also screen changed digits, lost negatives and spelling conflicts.
Qwen then compares remaining alternatives against the Japanese and makes
the final choice. Original wording is retained on a failed secondary check.
A missing model at preflight requires installing it or disabling the toggle.
Dual review can take longer. Individual model errors appear in the log.
The app requests model unloads on the local Ollama server between phases.
Avoid other jobs using those two models while this runs.

Open local reports > Dual-*.json lists selected Japanese lines, original
translations, candidate text where available, decisions and final drafts
before SRT formatting. Use start times to match the SRT. Source IDs can
differ from output IDs after filtering. A kept line can still be wrong.
The audit contains dialogue and file paths. It stays in the local reports
folder. Primary translations and review decisions are checkpointed.

Advanced > Confirmed names accepts Japanese=English pairs separated by
semicolons. Include aliases explicitly. Full names take precedence over
overlapping aliases. Use spellings appropriate for the current movie.
The field is remembered for that input. Missing confirmed
names get a targeted retry and unresolved mismatches are flagged. An
unmatched name is never blindly inserted into an unrelated sentence.

When the model recognizes two speakers within one cue, it can give each
a separate dash-prefixed line. No extra timestamps or speaker identities
are invented. This is text-based and cannot separate voices in the audio.
Common apologies no longer trigger a missing-negative warning by themselves.

AI denoising starts OFF when upgrading from 1.8.0. It remains available on
Speech. For a previous AI-on job, turn it ON before reusing that cache.
Dual review and confirmed names do not invalidate the speech cache.
New translation using cached speech runs speech recognition on a miss.
For strict offline operation use local models after setup and disconnect
internet access while retaining LAN access for mapped drives.

See TESTS.txt for the suggested first run. Earlier release notes follow.

EvelK Local Subtitles 1.8.0 | Windows x64

START HERE
Extract all files together into a fresh folder. Keep your current models,
runtime and prior app folder. Maximum Accuracy remains the default for
fresh preferences. Existing settings are remembered.

For Ultimate with AI denoising, run Prepare Ultimate.cmd once online.
It downloads gtcrn_simple.onnx from the sherpa-onnx speech enhancement
release, verifies a pinned SHA-256 checksum and tests one second of silence.
The model is stored under %LOCALAPPDATA%\EvelK\Models. The app uses
ONNX Runtime, already needed by faster-whisper. This preparation does
not download Whisper or Qwen. On a new PC first follow the main setup
instructions below for Prepare Models.cmd and Prepare Kotoba.cmd.

Run Start.cmd. Choose Ultimate Accuracy on the main screen. Use Speech
to toggle Enhanced audio recovery and AI denoising independently. Both
require Rescan long gaps. AI is enabled by default in Ultimate only.
For an install without GTCRN, uncheck AI denoising. No media is sent to
a translation service. Local Ollama must be running for English output.
The app calls ONNX Runtime's telemetry opt-out at startup. For strict
offline operation disconnect the internet after preparation, keeping LAN
access for network drives. The program is not a network firewall.

WHAT CHANGED
Ultimate uses Large-v3 and Kotoba with the existing conservative checks.
After initial recognition, it runs a CPU speech denoiser on remaining
gaps meeting the Gap setting. Kotoba reads the filtered windows. The app
requires support from the original, non-GTCRN audio before adding a line.
This can be another pass by the same model. It never rewrites the MP4.
GTCRN reduces noise. It cannot guarantee separation of voices or recover
every whisper. Look for GTCRN counts in the Local report and AI evidence
in Speech JSONL. A failed Ultimate AI worker is reported as a failure
instead of quietly publishing a reduced single-model result.

Ultimate uses gaps longer than 6.5 seconds as conversation boundaries,
up to ten surrounding cues per side, smaller translation batches, negative
meaning checks, and punctuation cleanup. These are heuristics. Its review
JSON prioritizes high, review and info items. IDs still refer to SRT order.
Standard, Enhanced and Maximum keep their original translation prompts.

CACHE TAB
Keep Japanese transcripts locally for reuse is on by default. Cache files
contain dialogue and paths under %LOCALAPPDATA%\EvelK\SpeechCache18.
Manage cached transcripts removes selected cache entries only. The primary
entry contains the first recognizer's candidates. Keeping it lets you
repeat Kotoba and the optional recovery passes without running Large-v3
again when the primary settings match. Changing track, path, file size,
modification time or relevant speech settings invalidates a matching hit.
The cache starts with runs made using 1.8.0. Existing reports are not
automatically imported. Turning it off stops new cache reads and writes.
Translation checkpoints and unfinished work are separate.

Normal / resume may reuse a completed output. For a fresh English copy
choose New translation using cached speech. This reruns translation and
uses a separate output name. A cache miss runs speech. Force fresh speech
and translation bypasses both caches for that run. A matching full movie
cache takes priority for a preview. Cue times are absolute and clipped
at the preview boundaries. A preview made before the full run can differ.
No new Speech report is expected on a complete cache hit.
The model field accepts an exact installed local Ollama tag. Keep qwen3:14b
for comparisons. Alternative models must support the app's JSON schema.

BATCH RECOVERY
Start.cmd offers to restore the last unfinished list, saved options and
remaining files. You can also use Resume unfinished batch in Cache. It
remembers one batch at a time and removes completed files from the list.
A new job may replace this list after confirmation. Checkpoints remain.
Keep mapped drives connected and the source files unchanged. Do not run
multiple batches simultaneously. The queue contains local paths and options.
The normal save destination remains beside the movie.

See TESTS.txt for the short A/B validation plan.

OLDER RELEASE NOTES AND REFERENCE
EvelK Local Subtitles 1.7.6 | Windows x64

SAVE AND RESUME UPDATE
Extract everything to a fresh folder and launch Start.cmd. Keep existing
models, preferences, reports and any unfinished job files in place.
For an interrupted 1.7.5 job, select the same input path and options.
This version intentionally preserves the 1.7.5 job and translation keys.
It checks matching legacy .progress.json and .progress.partial files and
local saves, preferring the most completed work. Legacy files are read only.
Look for Resuming in the report. If the temporary Japanese SRT or saved
job manifest was removed, speech processing may need to run again.

New checkpoints are saved under %LOCALAPPDATA%\EvelK\Progress15 with
an alternate file and retries for temporary locks. They are removed on
successful SRT publication. Existing legacy progress files are untouched.
The requested output folder stays the same. After repeated write errors,
look in %LOCALAPPDATA%\EvelK\RecoveredOutputs for a local copy. The job
will report a failed destination and skip embedding or burning in that case.
Existing SRT files are never intentionally replaced. Avoid running two
copies of the same job simultaneously. Treat saved progress as private.

RELEASE HISTORY
1.7.5

MAXIMUM ACCURACY 1.7.5
Extract the entire ZIP to a fresh folder. Keep the vendor folder alongside
Start.cmd. Run Start.cmd and reuse your installed runtime and cached models.
No extra software or downloads are needed on a working 1.7.4 installation.

In Speech, Enhanced audio recovery defaults to on. Turn it off to skip the
filtered pass while keeping the initial quiet search. It is available with
Maximum Accuracy and Rescan long gaps without VAD enabled. The selection
is saved. The Gap value controls the filtered pass. Try 20 seconds first.
Changing this option creates a separate Maximum job. Standard and Enhanced
keep their previous processing. SRT input skips speech processing.

The filtered pass can reuse saved offset results from the current run.
For closely spaced windows the filtered and original results must have
matching normalized wording, strong scores and closely aligned times.
Both may use Kotoba. Agreement is supporting evidence, not a guarantee.
The same checks apply to candidates from the padding of enhanced windows.
Overlapping captions remain blocked. Nearby repeats need separate timing
and strict support. Stock phrase, low confidence and loop checks remain.

Speech JSONL includes enhanced evidence with the timing difference in ms,
the original engine and the padding flag. Maximum summary reports enhanced
enabled (1 or 0). Nonzero recovery counters include enhanced confirmation,
enhanced close matches and enhanced boundary matches. New recoveries are
marked enhanced confirmation for review. Check the preview before burning.

For comparison with 1.7.4, select External SRT, 75 to 93 min, sensitivity
70, both recovery boxes on, Gap 20 and Limit Kotoba off. Select Full movie
after testing to clear the preview range.

RELEASE HISTORY

MAXIMUM ACCURACY 1.7.4
Extract all files together into a new folder. Launch Start.cmd. Existing
models and the Python environment can be reused. No new downloads are
required for a working 1.7.3 installation. Standard and Enhanced are unchanged.

Use Maximum Accuracy with Rescan long gaps enabled. Set Gap to 20 seconds
for a first test. The initial quiet search still caps the gap threshold at
5 seconds. After reconciliation, gaps at least as long as the selected
Gap setting receive an extra Kotoba pass on locally filtered audio. Turning
off Rescan long gaps disables both recovery searches. Shorter thresholds
can increase processing time. Keep Limit Kotoba unchecked for full coverage.

Quiet and full Kotoba windows follow the movie clock. Edges, speech
detection and context can still differ between previews and full runs.
A word-timed sentence can be confirmed using two or three consecutive
segments covering its wording. Only the original sentence is retained.
The additional pass uses mild spectral noise reduction, speech emphasis
and local gain. It never modifies the movie or replaces accepted cues.
Extra lines require supporting recognition on the unfiltered pass or a
shifted recheck. The recheck can use the same model, so errors remain
possible. Translation guidance addresses short replies and ambiguous idioms.

Check Speech JSONL for split evidence and enhanced confirmation events.
Maximum summary includes enhanced windows and final split confirmations.
The review JSON flags new recoveries for spot checks. Maximum jobs have
a new cache signature so earlier results are preserved.

PREVIOUS RELEASE NOTES

MAXIMUM ACCURACY RECOGNITION UPDATE
Extract the entire ZIP into a fresh folder, including vendor. Run Start.cmd.
The package includes the Janome 0.5.0 Japanese dictionary and software for
local pronunciation matching. It requires no additional online installation.
Third-party license and notices are in vendor/Janome-0.5.0.dist-info.
Keep your existing Python environment and downloaded models.

Normalizing kanji, kana and repeated phrases only changes comparisons.
The selected Japanese line is passed to Qwen in its original spelling.
Similar readings need overlapping times and sufficient recognition evidence.
Differences in negation, conflicting kanji, or unstable timing can prevent
a match. The scores are heuristics, not accuracy probabilities.
A shifted clip may confirm an edge reading if the other reading is away
from the edge. High-confidence single-model additions are flagged for
review. Short generic replies, likely loops and stock phrases are filtered.
Check Maximum speech decisions in the Local report and agreement evidence
and offset evidence in Speech JSONL. Final counts exclude overlaps.

Maximum Accuracy now has a separate job signature from 1.7.2. A previous
output will be left in place and the new file may have a numbered suffix.
For the 18-minute test choose External SRT, 75 to 93 minutes, sensitivity 70,
Rescan long gaps enabled and Limit Kotoba unchecked. Select Full movie
before starting a full batch. Existing SRT-only and video packaging tools
do not run speech recognition.

MAXIMUM ACCURACY STABILITY UPDATE
Extract the complete ZIP into a new folder. Keep the installed runtime,
model caches and existing files. Use Start.cmd from the new folder.
Maximum Accuracy creates a separate job from the 1.7.1 run. For the
SGKI-067 test, select External SRT, 75 to 93 minutes, sensitivity 70,
Rescan long gaps enabled, and leave Limit Kotoba unchecked.

Each speech model runs in its own process. Large-v3 uses word timing.
Kotoba uses segment timing with the overlapping and offset checks.
If a worker exits unexpectedly, its exit code and available diagnostics
are logged. The app can retry with CPU segment timing, which may take
longer. If Kotoba fails twice, the app can translate usable Large-v3
results. Look for WARNING in the Local report. Check fallback captions
carefully. No subtitles are invented when no usable speech survives.

The temporary folder needs about 70 MB for the 18-minute test, or
460 MB per two-hour movie, plus working space. Processed audio and
intermediate recognition data are kept locally during recognition and
removed after the job. Stopping the entire launcher can prevent cleanup.
Previously truncated logs do not contain a complete transcript.


MAXIMUM ACCURACY UPDATE
Extract the whole ZIP to a fresh folder. Run Start.cmd. Existing v1.7
Large-v3, Kotoba and Qwen installations are reused. The processing
profile selection is remembered. Select Maximum Accuracy for this update.
The new Maximum profile uses a separate job signature. Old results will
remain on disk. Expect a numbered filename where the base name is taken.
Standard, Enhanced, embedding and hardcoding retain their prior workflows.

For comparison, run External SRT with the 75 to 93 minute preset, leave
the Kotoba limit unchecked and leave Rescan long gaps enabled. Look in
Open local reports for the matching Local text file and Speech JSONL.
Reset to Full movie before processing an entire film.

The Maximum profile decodes padded audio windows and takes the first and
last timed words when available. It uses segment timing as a fallback.
The quiet speech pass scans gaps with capped, level-dependent gain.
Stock phrases, corrupt text and extreme confidence failures are screened
before matching. Overlapping readings that agree after punctuation and
kana normalization can rescue borderline candidates. For unconfirmed
single-model recovery lines, Kotoba checks a differently positioned clip.
A repeated reading is evidence, not proof. Weak or unverified additions
may be omitted. Strong primary speech can survive a disagreement with
a review flag. Additional passes can increase processing time.

Maximum speech decisions reports final agreements, offset confirmations,
word timing and remaining window-edge cues. Rejection counters count
candidate events and may include repeated attempts at the same words.
Click Open local reports for the full details. Speech logs can contain
the Japanese dialogue. The translation prompt also checks for common
homophones and Japanese sound-symbolic expressions. Check the results
before encoding permanent captions.

PROCESSING PROFILES
Extract to a new folder. Run Start.cmd and choose Processing profile
above the tabs. Run locally saves the selection for the next session.
Normal previews and batches share that choice. Check the saved range.
Select Standard to resume an unfinished v1.6.3 job with matching settings.
A different profile reserves a separate output if a previous file exists.

Standard uses the v1.6.3 single-model recognition and translation settings.
Enhanced uses the selected speech model, dynamic normalization, extra
sensitivity and a quiet-window pass. Leave Rescan long gaps enabled.
The primary sensitivity is boosted by 8 points up to 100. Recovery scans
gaps of 5 seconds or more, or your selected threshold if shorter.
Normalization affects only the audio used for recognition.

Maximum Accuracy is the initial default. It needs both Large-v3 and
Kotoba-Whisper v2.0 for new MP4 recognition. Run Prepare Models.cmd for
the base models and Prepare Kotoba.cmd once online if Kotoba is missing.
Recognition runs in sequence, then Qwen translates the merged transcript.
Kotoba normally checks the full selected range. Under Preview & input,
check Limit Kotoba to gaps and suspect speech for a faster targeted pass.
It uses transcript gaps when recovery is enabled, questionable scores,
repeated lines and recovered speech. It runs before translation. Later
[unclear] lines still get the separate text-based recovery pass.
If Kotoba is unavailable, choose Enhanced with Large-v3 instead.

The app screens Kotoba additions for confidence, timing, repetition and
overlap. It replaces a weak primary reading only for a strong, closely
aligned alternative. Model scores are estimates. Check recovered dialogue
against the audio. Noise may become more noticeable after normalization.
Open local reports for the longest gaps, recognition totals and Kotoba
decisions. The Speech JSONL logs include all transcript gaps of at least
5 seconds. Quiet gaps do not necessarily mean speech was missed.

Enhanced and Maximum Accuracy use more surrounding lines and check for
possible phonetic Japanese. Maximum Accuracy adds targeted checks on
names and speaker direction when Recheck uncertain and fast lines is on.
Japanese SRT input uses only the text features. Diagnostic comparisons
use Standard processing to keep the model tests separate. The existing
English SRT tools, embedding and hardcoding settings work as before.

TESTING QUIET DIALOGUE
Use the 75 to 93 minute preset for SGKI-067. Select External SRT and
run one profile at a time against the same MP4. Compare at 01:18:08
and 01:29:34. Check that quiet lines are supported by the audio.
Press Full movie before starting your next overnight batch.

TRANSLATION AND RECOVERY
Extract into a new folder and launch Start.cmd with Ollama running.
Standard and Enhanced can reuse a local v1.6 installation.
Check the output mode, range and name hints before starting.

New translations use up to ten cues per draft request and four per
review. Long or complex text and long pauses split groups earlier.
The app reads local Ollama replies as they arrive. A detected text loop
closes that request and triggers the smaller-batch retry path.

After the normal passes the app checks [unclear] captions separately.
It can use nearby Japanese text to propose wording. A second request
to the same model checks the wording against the target line alone.
Doubtful results stay [unclear]. The app skips sounds, weak recognition
and suspected artifacts when detected. Accepted replacements remain
flagged for human review. This step uses text only and cannot verify
what was actually spoken. It may increase processing time. Review the
English SRT before burning permanent subtitles if accuracy is important.

READING THE LOCAL REPORT
Open local reports and find BATCH SUMMARY at the end of the Local log.
Retry messages count failed draft and review requests, including nested
retries. Text after retries counts unique affected cues with usable text
excluding drafts preserved after a review request failed. It measures
availability of text, not translation accuracy. Context recovered counts
accepted replacements out of all unclear candidates, including skipped
ones. Recovery errors count failed context checks separately.
Still unclear shows the origin of the placeholder. Technical means the
draft retries failed. Model means the model itself marked the line unclear.
Legacy means an earlier checkpoint lacked the reason. A timestamp list
helps locate these lines. The per-movie SUMMARY includes retry_stats.
Stats cover saved v1.6.3 progress plus this run. Previous versions did
not record full retry counts in checkpoints.

Previously finished English SRTs are reused when settings match. They are
not revised automatically. To test a fresh translation without touching
older files, copy a source MP4 to a new folder and use a short preview.
Embedding and hardcoding are unchanged.

HARDCODED FILE SIZE
Extract into a new folder and run Start.cmd. Existing models and 1.6
preferences are reused. Embedded and external subtitle modes are unchanged.
In Hardcode, Near original (110%) is the new default. Other options are
Match original (100%), Reduced (80%), Enhanced (125%), Custom (10 to 500%)
and Constant quality (the previous behaviour with High/Balanced/Smaller).
Percentages apply to total source file size. Higher targets give the video
more space. They cannot restore detail missing from the original.
Choose CPU (x264) for two-pass size targeting. Auto tries NVIDIA NVENC
variable bitrate first and falls back to CPU. NVIDIA only requires a
compatible driver. Constant quality uses a single encode with no size goal.
Targets are estimates. Short clips, low-motion footage, unusual audio
and especially hardware encoding can produce different sizes. Previews
use a proportional budget. The console shows the estimate and actual size.
Select movies at the top to see the estimated full batch size in Hardcode.
For existing subtitles, Burn full movie shows an estimate after selection.
Use the original MP4 and matching English SRT or the embedded copy.
Avoid encoding an already hardcoded copy again.

RESUMING A TRANSLATION FROM 1.5 OR 1.6
Extract into a new folder. Start Ollama and run Start.cmd. Select the
original MP4 files with the same paths, audio track, model, range, name
hints, review and speech options. Choose Embedded subtitles for selectable
tracks or Hardcoded MP4 for permanent text. Check this setting on upgrade.
Keep the original .ja.srt and .progress.json files in place. Matching
jobs reuse saved progress. A changed source or options may start a new job.
Look for Resuming saved translation in the console or local report.

Malformed answers and token repetition errors trigger smaller batches
and a short single-caption retry with adjusted generation settings.
A failed review keeps the existing wording and flags it. An unresolved
translation becomes [unclear] and is eligible for the usual review passes.
Model availability, connection and disk errors remain visible as errors.
The end of the Local report lists successes, failures and timestamps of
retries or unresolved captions for this translation run. Check the flagged
English SRT lines before burning permanent captions. Use Open local reports
to find the log, including when review JSON export is turned off.

HARDCODED MP4
Extract to a fresh folder and open Start.cmd. Existing installations reuse
the runtime and models. Play Kodi-Test/English-Hardcoded.mp4 to check
burned text on your devices. The 10-second sample has silent audio.

Already translated? Go directly to Hardcode. These two buttons bypass
Whisper and Ollama and prompt for their own files.
1. For a .subtitled.mp4 with one tagged English text track, check Read
   embedded English. Otherwise leave it clear and choose the original
   MP4 and matching full English SRT when prompted. Use numbered UTF-8
   SRT cues with non-overlapping times on the original movie timeline.
2. Choose Preview existing subtitles. Start 0 uses the first caption and
   Duration 0 uses 15 seconds. Customize either under Preview & input.
   Use 00:30 for 30 seconds. A plain number means minutes.
3. Reopen Start.cmd, check the input choice again and choose Burn full
   movie. This button always uses the full movie regardless of the range.

For a new translation choose movies, set Translation output to Hardcoded MP4,
check the range in Preview & input and click Run locally. Full movie sets
both values to zero. Other ranges encode just the requested section.
English SRT output is retained beside the original for editing. The burned
copy needs no external subtitles. Japanese-only and comparison runs skip
video creation. External SRT is the initial output option.

The new Movie.hardsub.mp4 is written beside the source with a number added
if needed. Previews include the range. Original files are never replaced.
Keep free space for a new movie. Encoding can change quality and file size.
The text becomes permanent. Keep the original to correct errors later.
Start with Near original (110%) and CPU (x264) for close size control.
The console and local report show the encoder chosen. White Arial, black
outline and bottom margin scale with video height on 16:9 sources.
Output is SDR H.264 4:2:0 with source frame timing. Odd sizes are padded.
Detected PQ and HLG sources are rejected. Full AAC audio is copied.
Previews and other audio formats use stereo AAC. Text styling is replaced.
The burned copy omits selectable subtitles and ancillary data tracks.

JAPANESE SRT OUTPUT
Start.cmd > Preview & input > Save Japanese SRT beside the movie.
Default off for regular MP4 runs and previews. The same Japanese transcript
is used for translation, gap recovery, name detection and quality checks.
Turning this off also skips the extra recovery-only SRT. Logs and review
files may still include Japanese text. Existing files are left alone.
The separate Embedding tab setting for embedding Japanese is independent.
Japanese-only and diagnostic comparison modes still save Japanese SRTs.
The temporary transcript lives under %LOCALAPPDATA%\EvelK\Working15
until successful output. Rerun interrupted jobs with the same settings
to reuse it. An existing Japanese SRT supplied as input is never removed.
The choice is remembered after Run locally.

UPGRADE FROM 1.2 THROUGH 1.5.2
Extract this ZIP into a new folder. Keep existing 1.0 and 1.1 runtime folders.
Start Ollama, then run Start.cmd. Existing Large-v3 and Qwen3 14B downloads
are reused. For optional Japanese Kotoba-Whisper v2.0, run Prepare Kotoba.cmd
once online before selecting it. No new model is required for English output
from Japanese SRTs. No paid service, API key or media upload is required.

QUICK TEST FROM 1.4
Keep your original Speech-*.jsonl reports in the local reports folder.
Choose your full .v14.large.a1.v70.r20.ja.srt as input and select Full movie.
Keep both quality passes on. Check the Names field for stale per-movie hints.
This skips transcription. Recovery review requires an exact match between
the Japanese SRT and the accepted timestamps and text in a local report.
Look for "Matched speech report" and "Reviewing recovered cues" in the log.
Without a match, normal text checks continue without invented confidence
scores. You can also run the MP4 directly. Leave your v1.4 outputs in place.
Saved settings are copied from v1.5 or v1.4 on first use, with range, Japanese-only
and automatic embedding reset. The new settings are separate thereafter.

FIRST INSTALL ONLY
Install Ollama from https://ollama.com/download/windows and start it.
Run Prepare Models.cmd online. It can offer Python 3.11 using winget and
installs the runtime, Large-v3 and Qwen3 14B. Allow 25 GB for a fresh install.
If necessary install Python 3.11 x64 with Tk and the launcher. Update NVIDIA
drivers and Microsoft VC++ x64 runtime if CUDA or DLL errors occur.
Start.cmd uses the local server at 127.0.0.1:11434 and offline model loading.
After prep you can disconnect. To disable Ollama cloud features globally,
set user environment variable OLLAMA_NO_CLOUD=1 and restart Ollama.
Store files locally if you do not want network-share or cloud folder traffic.

TRANSLATION
Open Start.cmd. Select one or more MP4s or Japanese UTF-8 SRTs, or drop
them on the launcher. Do not mix a movie with a transcript of the same name.
Enter start and duration in decimal minutes, mm:ss or hh:mm:ss. Start 0
and duration 0 means full length. A duration of 0 means through the end.
Use 11:00 and 2:00 to test 11:00 through 13:00. Times round to seconds.
Output keeps the original movie clock, including for Japanese SRT input.
Preview jobs never auto-embed. Select Full movie to clear both fields.
Regular jobs remember settings including ranges and spelling hints in
%LOCALAPPDATA%\EvelK\subtitles14.json. Reset on the Quality tab.
Check the selected range and names before switching movies.

BREAKFAST TEST
Choose your MP4, click Compare detection at 11:00 – 13:00, then Run locally.
This preset uses Large-v3, sensitivity 70, a 20-second minimum gap and the
selected track. It compares Silero plus recovery against bypass alone.
No Ollama, translation or embedding is needed. This comparison does not
change saved preferences. Click Open local reports on the next launch.
Look in the newest Compare folder for Movie-1-comparison.txt. The two
Japanese tracks are grouped by 5-second start intervals. A + marks a cue
added by the recovery scan. Compare 11:38 onwards and the quiet lead-in.
A blank interval in both tracks is omitted. Check logs for failed passes.
Under Speech you can also compare Large-v3 against Kotoba with the same
options. Prepare both models first. Comparison always runs fresh.

SPEECH TAB (MP4 ONLY)
50 reproduces standard detection, 70 reproduces sensitive (default).
Higher values favor quiet speech at the cost of more false positives.
Bypass skips Silero, sending the entire range in up to about 25-second
chunks to Whisper. Whisper can still suppress silence. Turn off Rescan
to isolate the bypass. Additional gaps may appear at window boundaries.
Rescan (default on) checks gaps at least 20 seconds long after initial
recognition, including opening and closing gaps. It retries shorter chunks
without Silero or Whisper's usual silence threshold. Stronger confidence,
duration, repetition and language checks screen new candidates. Expect
longer runs. Review added cues against the audio. A confident mistake is
still possible and a genuine short reply may fail these checks.
Japanese transcript only skips Ollama. Regular runs reuse existing tracks.
To regenerate diagnostics, use comparison mode or move old outputs aside.

DIAGNOSTICS
Speech-*.jsonl records speech regions, excluded intervals, recognition
windows, candidates and scores, filter decisions and recovered timestamps.
No Whisper output means the engine returned no cue for that window.
Internal reasons are not exposed. Recovery-only Japanese SRTs are written
if lines were accepted. These are already merged into the Japanese track
before translation filters. Comparison files stay in the Compare folder.
Other diagnostics are under %LOCALAPPDATA%\EvelK\SubtitleReports.
They include filenames and dialogue. No audio is copied into reports.

A preview with no detected dialogue may not produce a file.
For MP4 choose the audio track by position (1 = first). Large-v3 is default.
Compare models using the same MP4 preview. SRT input bypasses both speech
models and voice detection. Sensitive helps soft speech but may admit noise.
Classic.cmd offers the direct Whisper mode with folder processing and CPU.
Classic uses Large-v3 only and has a separate preview minutes field.

QUALITY
An extra Qwen pass reviews recovered speech using Japanese dialogue, draft
English, nearby lines and recognition scores. Scores are indicators, not
calibrated probabilities. Unresolved guesses are flagged. This is a text
pass and cannot verify what was said against the actual sound.
The Japanese SRT retains original transcription results. Before translation,
likely video sign-offs are omitted. Generic meal and farewell phrases are
omitted only for recovered lines near sign-offs, with a food-context check
for meal phrases. A second screen catches English video outros. The text
log records omissions so false positives can be checked against the source.
Automatic name detection is a local Qwen scan of character name candidates.
Review the glossary. Manual spellings override the suggested ones.
When enabled, fast English lines may stay on screen up to 1.2 seconds
longer, using the free interval before the next cue, without moving starts.
Remaining fast cues are flagged. Turn off extensions for original end times.
Second pass (on) reconsiders uncertain or suspicious cues in the same local
Qwen model with wider context. It cannot hear missing words or see the movie.
Dialogue only (off) removes likely nonverbal kana sounds. It can miss short
actual responses. The normal filter also skips some mixed-script text and
likely media captions. Check logs for skipped material, including possible
false positives in multilingual dialogue. Repeated Japanese terms carry
earlier examples across batches. Manual name lists are per input.
Use Japanese=English separated by semicolons, e.g. トーマ=Tōma;トウマ=Tōma
Hints guide the model, not a guaranteed replacement.
Review JSON (on) is saved only for flags. Long gaps and short/long display
times alone are reported separately. Start times follow the retained source cues.
Use Open local reports for timings, GPU allocation if available, decisions
and errors. ETA is per translation pass. Loading reports every 20 seconds.
Reports and progress files can contain paths and dialogue.

OUTPUT AND RESUME
Full runs use Movie.en.srt and optional Movie.ja.srt and Movie.review.json
beside the source. Where names are occupied, .v15 or a numbered variant
is used instead. Previews include the selected start and duration in seconds.
A local Jobs15 index tracks inputs, timestamps and settings for resuming.
Open output folder is on the Embedding tab. It also applies to SRT input.
Local-*.summary.json in the reports folder combines processing times,
counts, glossary, recognition scores and quality checks for newly translated
files. Reports include filenames and may contain dialogue. Keep them local
unless you want to share them. New movie transcripts are saved before
the extra translation filters. The English file may have fewer cues.
Existing transcripts and English outputs are reused. Reselect the same
input and settings after interruption to resume from the local checkpoint.
Move matching outputs and progress files aside before replacing input with
different content under the same name or requesting a fresh run.
For optional manual text review share only selected .review.json entries.
Ask for a JSON object mapping quoted English cue IDs to revised single-line
English text, e.g. {"7":"Are you tired?"}. Check the edits before applying
them to the matching generated English SRT. A separate edited copy is saved.
Never use old edit IDs with a newer translation.

EMBEDDING
Open the Embedding tab. Check embedded tracks reads the actual file with
FFmpeg, including subtitle language, codec, default flag, readable count
and first and last cue times. This can take a while on network drives.
Reports are under Open local reports as Tracks-*.txt.
For existing MP4 timed text, Copy embedded MP4 tracks to MKV creates a
separate MKV with SRT text. If there are no embedded tracks, select
Use MKV with SRT for Kodi and Embed existing SRT files now. Choose the
original MP4 and your English SRT. Both paths bypass translation.
Leave Use MKV unchecked for MP4 timed text. For automatic output select
Embedded subtitles in Translation output. Preview and SRT inputs skip auto-embedding.
English default is a hint. The player controls visibility. Existing tracks
are retained, so use the original movie when adding subtitles from an SRT.
MKV copies video, audio and subtitle streams, not ancillary MP4 data tracks.
Text formatting may change. Allow enough free space for another movie.
Existing files are protected. A numbered name is used if needed.
Open the exact output from Kodi Videos > Files. Toggle subtitles on during
playback. Only a single embedded track may be present. Kodi-Test contains
two 16-second files with a changing English caption near the bottom.
The fixed heading at the top is part of the video.
