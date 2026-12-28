# SubForge

Local Japanese-to-English movie subtitles for Windows x64, by EvelK.

**SubForge 1.8.9** adds a preflight report before queue processing. Check the inputs, models, likely cache reuse and output destinations before starting an unattended batch. Existing EvelK settings, checkpoints and caches remain in place.

[Download 1.8.9](https://github.com/EvelK1203/SubForge/archive/5b041054b7f9810aec226e84d331add00d8df819.zip) · [Browse every version](CHANGELOG.md)

## Documentation for 1.8.9

| Guide | Start here for |
|---|---|
| [Installation guide](docs/INSTALL.md) | Windows setup, required and optional models, offline use, upgrades and troubleshooting |
| [User guide](docs/USER-GUIDE.md) | Quick workflows, every settings tab, Classic mode, reports, recovery and playback |
| [Roadmap](docs/ROADMAP.md) | Proposed releases, priorities and acceptance tests |

## First MP4 translation

1. Extract the complete application into a fresh local folder. Keep the vendor folder with the scripts.
2. Start Ollama. Run **Prepare Models.cmd**, then **Prepare Kotoba.cmd** for the default Maximum Accuracy profile. Alternatively choose Enhanced with Large-v3 if you prepared only the base models.
3. Open **Start.cmd** and choose an MP4. Test a known conversation with External SRT. Reset **Full movie** before starting a complete job.
4. Click **Check setup** to inspect the selection. Use **Run locally** and confirm the batch in the report to start.
5. To follow an unattended queue, enable **Advanced → Open progress page when processing starts**.

For a Japanese SRT or an existing English subtitle, see the [lighter installation paths](docs/INSTALL.md#choose-the-work-you-want-to-do).

The [historical notes](README.txt), [test plan](TESTS.txt) and [1.6.2 guide](EvelK-Local-Subtitles-1.6.2-Guide.pdf) reflect earlier stages of development. Use the guides above for 1.8.9 defaults and menu locations.

## History

Browse the [29 releases](CHANGELOG.md). Releases through 1.8.8 were reconstructed from the archived packages. SubForge 1.8.9 is the first release developed in this repository. Each release commit preserves the application code and bundled dictionary. GitHub copies exclude Kodi sample videos and trim third-party contact metadata. The [manifest](releases.json) lists commit IDs and SHA-256 checksums for the original ZIPs. GitHub-generated source downloads use different ZIP packaging.

Compare versions with `git diff 3358d49dfe c4bb74e480 -- local.py`. To inspect an older version separately, use `git worktree add --detach ../SubForge-1.7 534881766c`.

Keep private media, subtitle outputs and runtime reports outside this repository. Third-party notices for Janome are in the vendor directory.
