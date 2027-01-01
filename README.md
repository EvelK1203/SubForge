<p align="center">
  <img src="assets/subforge.png" width="280" alt="サブフォージ — SubForge">
</p>

# SubForge

[![Latest release](https://img.shields.io/github/v/release/EvelK1203/SubForge?color=006D68)](https://github.com/EvelK1203/SubForge/releases/latest) [![Release asset downloads](https://img.shields.io/github/downloads/EvelK1203/SubForge/total?label=asset%20downloads&color=006D68)](https://github.com/EvelK1203/SubForge/releases)

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-006D68)](LICENSE)

Create English subtitles from Japanese dialogue on a Windows PC. Start with an MP4 or a Japanese SRT, then save an English SRT, add selectable tracks to a video copy, or burn captions into an MP4.

**[Download SubForge for Windows x64](https://github.com/EvelK1203/SubForge/releases/latest)** · [Download the PDF guide](SubForge-1.8.22-Guide.pdf) · [Installation guide](docs/INSTALL.md) · [User guide](docs/USER-GUIDE.md)

**[1.8.22 replay guide](docs/TEST-1.8.22.md)** · Replay completed speech reports locally, inspect new Japanese captions and translate the combined SRT. Ultimate checks repeated readings and speaker roles.

Version **1.8.22** by EvelK. The public ZIP includes the Windows launchers and documentation. You can download it without a GitHub account or Git. The first setup downloads Python packages and the models you choose. Once prepared, SubForge can process locally without an internet connection or paid API key.

## Choose a starting point

| What you have | What to do |
|---|---|
| An MP4 with Japanese audio | Follow the [first translation](#first-translation) below. |
| A Japanese SRT | Install and start Ollama, run `ollama pull qwen3:14b` in Command Prompt, then open **Start.cmd** and select the SRT. Skip speech model downloads. |
| An English SRT and the original MP4 | Open **Start.cmd**. Use [Embedding](docs/USER-GUIDE.md#embedding) for switchable subtitles or [Hardcode](docs/USER-GUIDE.md#hardcode) for permanent captions. Neither manual tool requires Ollama. |
| A folder of movies | Test one file first, then follow the [batch checklist](docs/USER-GUIDE.md#first-movie-or-overnight-batch). |

## First translation

Use Windows x64 and Python 3.11 x64 with Tkinter. The launcher can offer to install Python through WinGet. Budget roughly 25 GB for the base setup, plus space for optional models and video copies. A compatible NVIDIA GPU speeds up recognition. CPU processing is available and can take longer.

1. **Download and extract the Windows ZIP.** On the [latest release](https://github.com/EvelK1203/SubForge/releases/latest), open **Assets** and choose the file ending in `-Windows.zip`. In File Explorer, choose **Extract All**. Open the extracted folder containing `Start.cmd`. Keep the scripts and `vendor` folder together.
2. **Prepare the models.** Install and start [Ollama for Windows](https://ollama.com/download/windows). Double-click **Prepare Models.cmd** and wait for **Local models ready**. Choose **Balanced** for a first run. For Maximum or Ultimate, see the [profile requirements](docs/INSTALL.md#3-install-the-runtime-and-translation-engine).
3. **Test a conversation.** Open **Start.cmd**, choose an MP4 and select **External SRT**. Under **Show advanced settings → Preview & input**, choose the Japanese audio track and set a two-minute range containing speech.
4. **Check and start.** Select **Check setup** to inspect the files, model availability and destination space. Return to settings, choose **Run locally** and confirm **Start with warnings** if the only warning is your intended preview. Leave the console open.
5. **Review the result.** Load the preview SRT in your player and seek to the selected passage in the original movie. Select **Full movie** before running the complete translation.

A full translation of `Movie.mp4` normally creates `Movie.en.srt` beside it. Video exports create new copies. If a name is occupied, check the saved path in the console.

## Batch processing and privacy

SubForge can reuse Japanese transcripts, resume interrupted translations and show progress in a local browser page. Enable **Advanced → Open progress page when processing starts** before starting a queue.

Reports and caches can contain filenames, paths and dialogue. Keep them local. For a public bug report, include the app version, profile, processing stage and a short redacted error. See [troubleshooting and reporting](docs/INSTALL.md#reporting-a-problem).

## Documentation and history

- [Installation and upgrades](docs/INSTALL.md) covers dependencies, optional models, offline setup and troubleshooting.
- [User guide](docs/USER-GUIDE.md) explains every control, output format, cache and recovery option.
- [Verification checklist](TESTS.txt) uses your own files and includes an offline SRT example.
- [Release history](CHANGELOG.md) lists downloadable versions and comparisons. [Roadmap](docs/ROADMAP.md) describes proposed work.

For published packages, use [GitHub Releases](https://github.com/EvelK1203/SubForge/releases). Verify a download against `SHA256SUMS.txt` attached to that release. For older snapshots and downloads, see the [release history](CHANGELOG.md). The [archive manifest](releases.json) records original package checksums, which differ from GitHub-generated ZIPs.

Earlier versions used the name **EvelK Local Subtitles**. The Windows data folders retain that name for compatibility. Third-party notices for [Janome](vendor/Janome-0.5.0.dist-info/NOTICE.txt) are included with its [license](vendor/Janome-0.5.0.dist-info/LICENSE.txt).

## License and community forks

Copyright © 2026 EvelK. SubForge is free to use, fork, modify and share for noncommercial purposes under the [PolyForm Noncommercial License 1.0.0](LICENSE). Community improvements are welcome. See [Contributing](CONTRIBUTING.md) for testing and pull requests.

If you share a copy or a fork, pass along the license text or its [official URL](https://polyformproject.org/licenses/noncommercial/1.0.0) and the [required attribution](NOTICE). For uses outside the license, including commercial use outside its exceptions, obtain separate permission from the relevant rights holders.

Bundled software, dictionaries and separately downloaded models retain their [own terms](THIRD_PARTY_NOTICES.md).
