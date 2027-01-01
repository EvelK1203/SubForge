# SubForge 1.8.22 · Offline replay and translation

Extract this complete ZIP into a separate folder. Start.cmd should show 1.8.22. No additional controls or model downloads are required for an existing Ultimate setup.

## Translate a replay transcript

After replaying a report as described below, select the combined Japanese SRT as the only input. Choose Ultimate Accuracy, Full movie, External SRT and New translation using cached speech. Leave Japanese transcript only off. Use qwen4:35b-a3b and gemma3:12b for the same model comparison. Save the English SRT and Local, Review and Dual reports. Compare by timestamp. Inserted lines change the numbering.

## Replay other completed jobs

Open Replay Speech.cmd and choose a complete Speech JSONL from an Ultimate run. A new numbered folder beside the report contains combined.ja.srt, decisions.json and, when there are additions, proposed.ja.srt. Only combined.ja.srt should be translated. The shorter file is for checking changes. The input stays intact. Replay does not open the movie or call a model. It cannot obtain a fresh reading or restore missing audio. Older reports without detailed recovery attempts use the legacy speech consensus check.

## Interpretation

The new pass weighs timed readings from distinct decoding methods. It requires an exact reliable match. Phonetic resemblance and partial dialect endings can add support. A weak reading cannot add dialogue on its own. Several passes can share the same model and mistakes. A verify decision stays out of offline output. Live movie processing can try up to 16 additional compressed windows to resolve uncertain matches. Earlier transcript cache keys are refreshed for this stage.

Role checks compare Japanese subject and object markers, passive constructions and selected causative patterns. Contextual corrections affect the translation input only. Review the Local report for those changes. Speech confidence information may be unavailable when a combined SRT differs from the original speech report. Test new material before relying on the changes for unattended jobs.
