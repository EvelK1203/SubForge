SubForge 1.9.0 beta 1 | Open docs/BETA-1.9.0.md first.

Translation instructions inherited from SubForge 1.8.22
Japanese-to-English subtitles by EvelK

Start here
https://github.com/EvelK1203/SubForge

Download the public ZIP without signing in
https://github.com/EvelK1203/SubForge/archive/refs/heads/main.zip

1. Extract the complete ZIP. Open the folder containing Start.cmd.
2. For a Japanese MP4, install and start Ollama for Windows.
   https://ollama.com/download/windows
3. Run Prepare Models.cmd and wait for Local models ready.
   Balanced is the default. See docs/USER-GUIDE.md for accuracy profiles.
   The launchers can offer to install Python 3.11 x64 if needed.
4. Run Start.cmd. Choose a movie and a profile. Use Show advanced settings for previews.
   Select External SRT, then Check setup. Resolve any errors.
5. Choose Run locally and confirm the preview. Keep the console open.
   A new session starts at Full movie. Saved unfinished queues retain their range.

Already have Japanese subtitles? You can skip the speech models.
Start Ollama, run ollama pull qwen3:14b in Command Prompt, then use
Start.cmd to select the Japanese SRT.

Already have English subtitles? Use the manual Embedding or Hardcode
buttons in Start.cmd. These tools need no translation models.

The first setup needs internet access. After preparation, processing
can run locally. Keep existing EvelK settings and caches when upgrading.

Read docs/INSTALL.md and docs/USER-GUIDE.md in a text editor or online.
https://github.com/EvelK1203/SubForge/blob/main/docs/INSTALL.md
https://github.com/EvelK1203/SubForge/blob/main/docs/USER-GUIDE.md

For previous versions, see CHANGELOG.md. Older instructions and defaults
are preserved in the archived versions. Keep personal reports private.

Copyright © 2026 EvelK
SubForge is available under the PolyForm Noncommercial License 1.0.0.
Noncommercial forks and contributions are welcome. See LICENSE, NOTICE,
THIRD_PARTY_NOTICES.md and CONTRIBUTING.md in this folder.
