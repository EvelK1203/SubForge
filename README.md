# SubForge

Local Japanese-to-English movie subtitles for Windows x64, by EvelK.

SubForge preserves the original **EvelK Local Subtitles** application. The latest archived build is **1.8.8**. The existing app name, settings and cache locations remain unchanged.

[Download 1.8.8](https://github.com/EvelK1203/SubForge/archive/c4bb74e480a4978fcf6bbd7c67c424fd61163c35.zip) · [Browse every version](CHANGELOG.md)

## Getting started

1. Extract a release into its own local folder. Keep the vendor folder with the scripts.
2. For a fresh installation, set up Python 3.11 x64 with Tk, a compatible NVIDIA CUDA environment and Ollama. Start Ollama and run **Prepare Models.cmd** with internet access for the initial downloads. Optional models have separate preparation scripts.
3. Run **Start.cmd**. Select an MP4 or Japanese SRT. Preview a short passage before queuing full movies.
4. Choose an English SRT, switchable subtitles or a hardcoded video. Check the results before replacing any originals. For unattended batches, enable **Open progress page when processing starts** in Advanced.

Read the [current notes](README.txt) and [test plan](TESTS.txt). The [1.6.2 guide](EvelK-Local-Subtitles-1.6.2-Guide.pdf) describes an older interface.

## History

Browse the [28 releases](CHANGELOG.md). The Git history was reconstructed from archived packages using their creation timestamps. Each release commit preserves the application code and bundled dictionary. GitHub copies exclude Kodi sample videos and trim third-party contact metadata. The [manifest](releases.json) lists commit IDs and SHA-256 checksums for the original ZIPs. GitHub-generated source downloads use different ZIP packaging.

Compare versions with `git diff 3358d49dfe c4bb74e480 -- local.py`. To inspect an older version separately, use `git worktree add --detach ../SubForge-1.7 534881766c`.

Keep private media, subtitle outputs and runtime reports outside this repository. Third-party notices for Janome are in the vendor directory.
