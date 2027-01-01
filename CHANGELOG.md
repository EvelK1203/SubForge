# SubForge release history

## 1.8.22 · Windows x64 · December 31, 2026

[Download 1.8.22](https://github.com/EvelK1203/SubForge/archive/091f23775acb65b87430898c166f17a1e304e55c.zip) · [Browse files](https://github.com/EvelK1203/SubForge/tree/091f23775acb65b87430898c166f17a1e304e55c) · [Compare with previous public version](https://github.com/EvelK1203/SubForge/compare/b6f0e19fa8493fe69ed32050bdbd9bbba9ffed67...091f23775acb65b87430898c166f17a1e304e55c)

This public version incorporates the 1.8.10 through 1.8.21 test builds. Upgrade by extracting the complete archive to a fresh folder. Existing model downloads can be reused. Finish active queues with their original version first.

### Changes

- Add weighted speech agreement, adaptive timing and optional confirmation windows.
- Preserve original accepted captions during replay and export a combined transcript.
- Check speaker direction and flag unsupported changes in Ultimate review.

### Validation and limits

The packaged build passed 112 automated tests. Offline replay and a full Japanese SRT translation were checked on one title. A fresh multi-title MP4 batch with the final recovery changes still needs validation. Speech recognition can miss dialogue, and the translation can reverse speaker roles. Spot-check important passages before relying on them.

[Installation](docs/INSTALL.md) · [Replay guide](docs/TEST-1.8.22.md) · [Batch checklist](docs/USER-GUIDE.md#first-movie-or-overnight-batch)

## 1.8.21 · Windows test build

- Add bounded dialogue recovery, staggered-turn confirmation and conservative end-credit detection for Ultimate.
- Add contextual dialect and recognition checks, unfinished clause warnings and one retry for token-limited dual review.
- Refresh affected speech cache entries and Ultimate translation checkpoints.

## 1.8.20 · Windows test build

- Index recurring terms and similar readings within each Ultimate translation job.
- Supply regional expression hints, contextual spelling alternatives and conservative participant checks.
- Normalize overlapping Japanese SRT imports for Ultimate. Keep English validation strict.

## 1.8.19 · Test build · December 30, 2026

- Normalize saved and newly detected speech intervals before sorting them in Ultimate Accuracy.
- Keep completed speech results and report a warning if final gap checks fail.

## 1.8.18 · Test build · December 30, 2026

- Add weighted speech evidence and two-window retries for selected gaps in Ultimate Accuracy.
- Retain window boundary evidence, check Japanese wording and timing, and protect existing captions.
- Record decisions and rejection reasons locally. Replay Speech.cmd can assess existing speech diagnostics without another transcription.
- Refresh Ultimate speech cache keys to include the additional evidence.

[Validation and replay guide](docs/TEST-1.8.18.md)

## 1.8.17 · Test build · December 30, 2026

- Group two to five connected captions for review in Ultimate Accuracy. Preserve IDs and timing and roll back the whole proposal when any check fails.
- Give the reviewer nearby English and Japanese. Check for duplicated clauses, lost warnings, and dropped conditions.
- Normalize supported recurring name variants per movie. Flag repeated chant candidates and retain withheld drafts for review.
- Separate routine safeguards from actionable issues. Keep models and presets unchanged.

[Validation guide](docs/TEST-1.8.17.md)

## 1.8.16 · Test build · December 30, 2026

- Preserve continuous statements and questions at export in Ultimate Accuracy, including pairs the translator already considered correct.
- Rebalance one-word fragments of approved sentences when timing allows, preserving all words and both timestamps.
- Log formatting changes separately and verify saved English SRT text and timing before video export.

[Export checks and testing](docs/TEST-1.8.16.md)

## 1.8.15 · Test build · December 30, 2026

- Ultimate Accuracy with dual review checks sentence boundaries and repeated clauses across pairs of captions. The primary translator drafts both fragments together, then the reviewer accepts or rejects the pair.
- Preserve both timestamps on approved edits and retain original text on failed checks. Record decisions in the Dual report and stage timing in the Local report.
- Reuse compatible speech caches and 1.8.14 preferences. No new controls or model downloads.

[Testing and profile settings](docs/TEST-1.8.15.md)

## 1.8.14 · Test build · December 30, 2026

- Added automatic Fast, Balanced, Maximum Accuracy and Ultimate Accuracy settings, a Custom indicator and collapsible advanced tabs. Output choices stay independent.
- Reset preview, diagnostic, Japanese-only and one-run cache choices on new launches. Queue resumes retain their settings.
- Added adjacent caption context and checks for repeated clauses in translation review. Preserved open sentence punctuation in Ultimate.
- Adjusted Qwen4 memory fallback to recheck borderline free RAM and reconsider the requested model on each movie.

[Profile settings and testing](docs/TEST-1.8.14.md)

## 1.8.13 · Test build · December 30, 2026

- Added a third audio check for clipped Japanese readings and an optional double check of unconfirmed candidates.
- Added isolated verification for suspicious drafts on Maximum and Ultimate. Reviewers cannot replace ambiguous lines with new interpretations.
- Collected models on Translation, enabled unresolved audio retries in the Ultimate preset and separated informational captions from the main review count.
- Added a settings summary and approximate batch time to Check setup.

[Installation and test protocol](docs/TEST-1.8.13.md)

## 1.8.12 · Test build · December 30, 2026

- Added local checks for fragmented Japanese, suspicious references, unsupported name changes and reviewer guesses. Rejected edits appear in the local log and dual review audit.
- Added spoken-English guidance, same-scene translation context, targeted audio priority and a second original-audio window for some borderline whispers.
- Added opt-in profile presets, Maximum dual review, a Qwen4 memory check with optional Qwen3 fallback and a Gemma-only A/B benchmark.

[Installation and test protocol](docs/TEST-1.8.12.md)

## 1.8.11 · Test build · December 29, 2026

- Added word timing confirmation, short phrase recovery, a separate unconfirmed Japanese listening file and audio retries for unresolved English cues.
- Added selectable dual review, a three-pair benchmark, model switch timings and memory history.
- Added checks for placeholder names, untranslated text and variant name spellings. Saved preferences are separate from 1.8.10.

[Testing instructions](docs/TEST-1.8.11.md)

## 1.8.10 · Test build · December 29, 2026

- Added optional Ultimate Whisper recovery, including Japanese-only previews, separate cache matching and an additions-only report.
- Added independent local model comparison with a timed reference, HTML, quality reports, memory sampling and model-specific resume.
- Fixed an undefined variable while reusing the primary speech cache.

[Testing instructions](docs/TEST-1.8.10.md)

## Archived versions

SubForge 1.8.9 follows the 28 archived EvelK Local Subtitles releases. Dates use Toronto time. Historical GitHub commits have later import dates.

**Browse** opens the exact files in that version. **Download** gets a GitHub-generated ZIP. Extract the whole directory before running Start.cmd. The code and dictionary files match the original builds. The GitHub copies omit Kodi sample videos from 1.5.2 onward. From 1.7.3 onward Janome package metadata is trimmed to version, name and licensing fields, and its RECORD checksum is updated. The [manifest](releases.json) records the checksums of the original packages, which differ from GitHub's repackaged downloads.

| Version | Archived | Changes | Files | Compare |
|---|---|---|---|---|
| [v1.8.9](https://github.com/EvelK1203/SubForge/tree/5b041054b7f9810aec226e84d331add00d8df819) | 2026-12-28 | Batch preflight, output and reuse estimates, and SubForge window branding. | [Download](https://github.com/EvelK1203/SubForge/archive/5b041054b7f9810aec226e84d331add00d8df819.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/c4bb74e480a4978fcf6bbd7c67c424fd61163c35...5b041054b7f9810aec226e84d331add00d8df819) |
| [v1.8.8](https://github.com/EvelK1203/SubForge/tree/c4bb74e480a4978fcf6bbd7c67c424fd61163c35) | 2026-12-27 | Live batch dashboard, finish estimates and cached quiet-speech analysis. | [Download](https://github.com/EvelK1203/SubForge/archive/c4bb74e480a4978fcf6bbd7c67c424fd61163c35.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/3358d49dfef592454e2c730589f255c4f7aeff7b...c4bb74e480a4978fcf6bbd7c67c424fd61163c35) |
| [v1.8.7](https://github.com/EvelK1203/SubForge/tree/3358d49dfef592454e2c730589f255c4f7aeff7b) | 2026-12-27 | Fixed the movie selection callback in the Windows interface. | [Download](https://github.com/EvelK1203/SubForge/archive/3358d49dfef592454e2c730589f255c4f7aeff7b.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/e8b212b49545a9abe965187c7c08f29cf14b386d...3358d49dfef592454e2c730589f255c4f7aeff7b) |
| [v1.8.6](https://github.com/EvelK1203/SubForge/tree/e8b212b49545a9abe965187c7c08f29cf14b386d) | 2026-12-27 | Optional per-movie spellings and configurable quiet-gap scanning. | [Download](https://github.com/EvelK1203/SubForge/archive/e8b212b49545a9abe965187c7c08f29cf14b386d.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/41308cb1e37b8358133add663d0720a387601386...e8b212b49545a9abe965187c7c08f29cf14b386d) |
| [v1.8.5](https://github.com/EvelK1203/SubForge/tree/41308cb1e37b8358133add663d0720a387601386) | 2026-12-27 | Two-line subtitle layout, perspective checks and separate reports. | [Download](https://github.com/EvelK1203/SubForge/archive/41308cb1e37b8358133add663d0720a387601386.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/e4cbf86548ba857896ef395f90d479d7a06535f8...41308cb1e37b8358133add663d0720a387601386) |
| [v1.8.4](https://github.com/EvelK1203/SubForge/tree/e4cbf86548ba857896ef395f90d479d7a06535f8) | 2026-12-27 | Audio corrections, speaker segmentation and number handling. | [Download](https://github.com/EvelK1203/SubForge/archive/e4cbf86548ba857896ef395f90d479d7a06535f8.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/94ed0dcca100a594aa26c2bfa1bc11cf107fa552...e4cbf86548ba857896ef395f90d479d7a06535f8) |
| [v1.8.3](https://github.com/EvelK1203/SubForge/tree/94ed0dcca100a594aa26c2bfa1bc11cf107fa552) | 2026-12-27 | Focused audio rechecks for uncertain passages. | [Download](https://github.com/EvelK1203/SubForge/archive/94ed0dcca100a594aa26c2bfa1bc11cf107fa552.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/15d071da0bca18b09788c531a58ebcb8017ad939...94ed0dcca100a594aa26c2bfa1bc11cf107fa552) |
| [v1.8.2](https://github.com/EvelK1203/SubForge/tree/15d071da0bca18b09788c531a58ebcb8017ad939) | 2026-12-27 | Duplicate protection, isolation of review targets and shared names. | [Download](https://github.com/EvelK1203/SubForge/archive/15d071da0bca18b09788c531a58ebcb8017ad939.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/f5295206d8a930d5ef77463ed56d003ee18bbc5b...15d071da0bca18b09788c531a58ebcb8017ad939) |
| [v1.8.1](https://github.com/EvelK1203/SubForge/tree/f5295206d8a930d5ef77463ed56d003ee18bbc5b) | 2026-12-27 | Optional second-model translation review. | [Download](https://github.com/EvelK1203/SubForge/archive/f5295206d8a930d5ef77463ed56d003ee18bbc5b.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/24fcb18117cc60e407bd2afe062af68aa7bb9afc...f5295206d8a930d5ef77463ed56d003ee18bbc5b) |
| [v1.8.0](https://github.com/EvelK1203/SubForge/tree/24fcb18117cc60e407bd2afe062af68aa7bb9afc) | 2026-12-27 | Ultimate profile, optional denoising and reusable transcription cache. | [Download](https://github.com/EvelK1203/SubForge/archive/24fcb18117cc60e407bd2afe062af68aa7bb9afc.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/e294f5760e566525ce8b322613be908f7dac414e...24fcb18117cc60e407bd2afe062af68aa7bb9afc) |
| [v1.7.6](https://github.com/EvelK1203/SubForge/tree/e294f5760e566525ce8b322613be908f7dac414e) | 2026-12-27 | Local checkpoints and recovery from interrupted network saves. | [Download](https://github.com/EvelK1203/SubForge/archive/e294f5760e566525ce8b322613be908f7dac414e.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/df8a07dabb0b7c9961ce3349f55868afb05b7733...e294f5760e566525ce8b322613be908f7dac414e) |
| [v1.7.5](https://github.com/EvelK1203/SubForge/tree/df8a07dabb0b7c9961ce3349f55868afb05b7733) | 2026-12-26 | Optional enhanced audio recovery with a filtered pass. | [Download](https://github.com/EvelK1203/SubForge/archive/df8a07dabb0b7c9961ce3349f55868afb05b7733.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/7d3462e482e75b7c28afa55a35648284a888954e...df8a07dabb0b7c9961ce3349f55868afb05b7733) |
| [v1.7.4](https://github.com/EvelK1203/SubForge/tree/7d3462e482e75b7c28afa55a35648284a888954e) | 2026-12-26 | Additional Whisper recovery in long gaps. | [Download](https://github.com/EvelK1203/SubForge/archive/7d3462e482e75b7c28afa55a35648284a888954e.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/29336e47b5f8553316a5a85b5ec9795a6d55d2f5...7d3462e482e75b7c28afa55a35648284a888954e) |
| [v1.7.3](https://github.com/EvelK1203/SubForge/tree/29336e47b5f8553316a5a85b5ec9795a6d55d2f5) | 2026-12-26 | Janome pronunciation matching to compare recognition results. | [Download](https://github.com/EvelK1203/SubForge/archive/29336e47b5f8553316a5a85b5ec9795a6d55d2f5.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/fcec64fa304af9d2818d89dbf841b56c16ad55f7...29336e47b5f8553316a5a85b5ec9795a6d55d2f5) |
| [v1.7.2](https://github.com/EvelK1203/SubForge/tree/fcec64fa304af9d2818d89dbf841b56c16ad55f7) | 2026-12-26 | Isolated speech worker for more reliable model transitions. | [Download](https://github.com/EvelK1203/SubForge/archive/fcec64fa304af9d2818d89dbf841b56c16ad55f7.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/2c029a0b35aa614f7788d3dcb66db5b9af6ccb6f...fcec64fa304af9d2818d89dbf841b56c16ad55f7) |
| [v1.7.1](https://github.com/EvelK1203/SubForge/tree/2c029a0b35aa614f7788d3dcb66db5b9af6ccb6f) | 2026-12-26 | Maximum Accuracy with overlapping quiet-speech windows and refined timing. | [Download](https://github.com/EvelK1203/SubForge/archive/2c029a0b35aa614f7788d3dcb66db5b9af6ccb6f.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/534881766c6c15bbf44c4f52d0f6beb33d71b88f...2c029a0b35aa614f7788d3dcb66db5b9af6ccb6f) |
| [v1.7](https://github.com/EvelK1203/SubForge/tree/534881766c6c15bbf44c4f52d0f6beb33d71b88f) | 2026-12-26 | Processing profiles for different accuracy and runtime needs. | [Download](https://github.com/EvelK1203/SubForge/archive/534881766c6c15bbf44c4f52d0f6beb33d71b88f.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/8d968135a60b3d0c6b31b6296caaf3f726d7056d...534881766c6c15bbf44c4f52d0f6beb33d71b88f) |
| [v1.6.3](https://github.com/EvelK1203/SubForge/tree/8d968135a60b3d0c6b31b6296caaf3f726d7056d) | 2026-12-26 | Translation retry and recovery improvements. | [Download](https://github.com/EvelK1203/SubForge/archive/8d968135a60b3d0c6b31b6296caaf3f726d7056d.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/e5992220fd1c0fb9c634fa31c8665754accc42bb...8d968135a60b3d0c6b31b6296caaf3f726d7056d) |
| [v1.6.2](https://github.com/EvelK1203/SubForge/tree/e5992220fd1c0fb9c634fa31c8665754accc42bb) | 2026-12-25 | Size controls for hardcoded video exports. | [Download](https://github.com/EvelK1203/SubForge/archive/e5992220fd1c0fb9c634fa31c8665754accc42bb.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/64244d5884765106abcf638c0f431060d6fc1e61...e5992220fd1c0fb9c634fa31c8665754accc42bb) |
| [v1.6.1](https://github.com/EvelK1203/SubForge/tree/64244d5884765106abcf638c0f431060d6fc1e61) | 2026-12-25 | Resume support for interrupted translations from 1.5 and 1.6. | [Download](https://github.com/EvelK1203/SubForge/archive/64244d5884765106abcf638c0f431060d6fc1e61.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/d9473927c2c69096e531148155132252ecc35b83...64244d5884765106abcf638c0f431060d6fc1e61) |
| [v1.6](https://github.com/EvelK1203/SubForge/tree/d9473927c2c69096e531148155132252ecc35b83) | 2026-12-25 | Hardcoded MP4 export and a sample for playback checks. | [Download](https://github.com/EvelK1203/SubForge/archive/d9473927c2c69096e531148155132252ecc35b83.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/e9ce041bfd112fb3ba0ec975760fe107e3485179...d9473927c2c69096e531148155132252ecc35b83) |
| [v1.5.2](https://github.com/EvelK1203/SubForge/tree/e9ce041bfd112fb3ba0ec975760fe107e3485179) | 2026-12-25 | Embedded subtitle playback tests for MP4 and MKV. | [Download](https://github.com/EvelK1203/SubForge/archive/e9ce041bfd112fb3ba0ec975760fe107e3485179.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/9be347334b3b4cfd16762a344d5a3f105505de08...e9ce041bfd112fb3ba0ec975760fe107e3485179) |
| [v1.5.1](https://github.com/EvelK1203/SubForge/tree/9be347334b3b4cfd16762a344d5a3f105505de08) | 2026-12-25 | Optional Japanese SRT export for cleaner media folders. | [Download](https://github.com/EvelK1203/SubForge/archive/9be347334b3b4cfd16762a344d5a3f105505de08.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/9f965964e5525e9af3568c3687a78f3d45406fcb...9be347334b3b4cfd16762a344d5a3f105505de08) |
| [v1.5](https://github.com/EvelK1203/SubForge/tree/9f965964e5525e9af3568c3687a78f3d45406fcb) | 2026-12-25 | Quality checks for recovered cues and matching speech reports. | [Download](https://github.com/EvelK1203/SubForge/archive/9f965964e5525e9af3568c3687a78f3d45406fcb.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/dc033299c394207310be0ab563a5214d7cd9903f...9f965964e5525e9af3568c3687a78f3d45406fcb) |
| [v1.4](https://github.com/EvelK1203/SubForge/tree/dc033299c394207310be0ab563a5214d7cd9903f) | 2026-12-25 | Speech detection controls and recovery of quiet dialogue. | [Download](https://github.com/EvelK1203/SubForge/archive/dc033299c394207310be0ab563a5214d7cd9903f.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/37be3c40ec010bbde5971b05431eff3e1902dbbe...dc033299c394207310be0ab563a5214d7cd9903f) |
| [v1.3](https://github.com/EvelK1203/SubForge/tree/37be3c40ec010bbde5971b05431eff3e1902dbbe) | 2026-12-25 | Custom preview lengths, Kotoba preparation and subtitle embedding. | [Download](https://github.com/EvelK1203/SubForge/archive/37be3c40ec010bbde5971b05431eff3e1902dbbe.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/87f1c3f9df71b1b638620c02f788ca19e02682bd...37be3c40ec010bbde5971b05431eff3e1902dbbe) |
| [v1.2](https://github.com/EvelK1203/SubForge/tree/87f1c3f9df71b1b638620c02f788ca19e02682bd) | 2026-12-25 | Separate Japanese transcription and local Ollama translation, with Japanese SRT input. | [Download](https://github.com/EvelK1203/SubForge/archive/87f1c3f9df71b1b638620c02f788ca19e02682bd.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/079035fc034650a7f570080ed996458c7a0e1c16...87f1c3f9df71b1b638620c02f788ca19e02682bd) |
| [v1.1](https://github.com/EvelK1203/SubForge/tree/079035fc034650a7f570080ed996458c7a0e1c16) | 2026-12-25 | Faster-Whisper Large-v3 and filtering for repeated or hallucinated speech. | [Download](https://github.com/EvelK1203/SubForge/archive/079035fc034650a7f570080ed996458c7a0e1c16.zip) | [Diff](https://github.com/EvelK1203/SubForge/compare/487d6d5482aeeb9a7a2b8e6bce32d6a354f16d10...079035fc034650a7f570080ed996458c7a0e1c16) |
| [v1.0](https://github.com/EvelK1203/SubForge/tree/487d6d5482aeeb9a7a2b8e6bce32d6a354f16d10) | 2026-12-24 | Initial Windows batch launcher with local Whisper transcription and translation. | [Download](https://github.com/EvelK1203/SubForge/archive/487d6d5482aeeb9a7a2b8e6bce32d6a354f16d10.zip) | Initial |
