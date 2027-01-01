<img align="right" src="../assets/subforge-small.png" width="80" alt="SubForge">

# SubForge installation guide

**Windows x64 · Version 1.8.22 · EvelK**

[User guide](USER-GUIDE.md) · [Roadmap](ROADMAP.md) · [Project home](../README.md) · [PDF manual](../SubForge-1.8.22-Guide.pdf)

**[Download the public Windows ZIP](https://github.com/EvelK1203/SubForge/archive/refs/heads/main.zip)**. No GitHub account or Git installation is required. The ZIP includes the application scripts. The preparation commands download dependencies and models separately.

**First installation?** Choose your workflow below, then follow steps 1–4. For a quick test without a movie, use the [sample Japanese SRT](../TESTS.txt).

For offline speech replay, follow the [1.8.22 replay guide](TEST-1.8.22.md). The main window displays **SubForge 1.8.22 | EvelK**. Existing users can extract into a fresh folder and run Start.cmd. Check that the models required by the selected profile are installed. Keep the existing EvelK folders.

## Choose the work you want to do

The first launch of any supplied command sets up the shared Python environment if needed. Download only the models your workflow uses. Use the same Windows account for preparation and processing.

| Goal | Prepare once while online | What to select |
|---|---|---|
| Translate an MP4 with the factory settings | Start Ollama and run **Prepare Models.cmd** | Balanced |
| Translate an MP4 with one speech model | Start Ollama and run **Prepare Models.cmd** | Balanced or Fast, Whisper Large-v3 |
| Translate an existing Japanese SRT | Start Ollama, run `ollama pull qwen3:14b`, then **Start.cmd** to install dependencies | External SRT. No speech download needed |
| Produce Japanese only, or run Classic without Ollama | Install the runtime and download Large-v3 using the commands below | Fast with Japanese transcript only, or **Classic.cmd** |
| Embed or burn an existing English SRT | Run **Start.cmd** to install the runtime | Use the manual buttons on Embedding or Hardcode. No Ollama or speech models needed |
| Use Ultimate Accuracy with every optional check | Prepare both base models and Kotoba. Run **Prepare Ultimate.cmd**, `ollama pull gemma3:12b` and `ollama pull qwen4:35b-a3b` | Ultimate Accuracy |

**Prepare Ultimate.cmd** installs the optional denoiser. The Ultimate preset enables AI denoising. Install the other models separately using the steps below.

## 1. Check the PC

| Component | What to check |
|---|---|
| Operating system | Windows x64 with a writable local user profile, a graphical desktop and a browser for the optional dashboard. |
| Python | Use **Python 3.11 x64** with Tkinter, pip, venv and the Windows Python launcher. The setup script can offer a per-user installation using WinGet. |
| CPU and memory | A 64-bit CPU is supported. Speech uses CPU INT8 if CTranslate2 detects no CUDA device. Allow memory for decoded audio, speech recognition and the selected translation model. No fixed RAM or VRAM minimum is enforced. Test a representative movie before an overnight queue. |
| Graphics | A compatible NVIDIA GPU and driver accelerate speech using CUDA FP16. NVENC is a separate H.264 encoder capability. CPU x264 is available for hardcoding. The main GUI has no GPU selector. |
| Storage | The launcher advises 12 GB for runtime setup. Budget roughly 25 GB total for a first base install, then additional space for Kotoba, Gemma, model caches, temporary audio and output copies. Keep space available on both the system drive and destination. |
| Source and destination | Read access to the input and permission to create and rename files beside it. For a NAS, verify the share under the Windows account that will run the job. An embedded movie needs approximately one additional movie's worth of space. |
| Network | Internet for first installation and model downloads. Normal processing uses installed models and the loopback Ollama API. A NAS still needs its LAN connection. No paid API key is used. |

For a dozen 1.3 GB movies, 110% hardcoding targets about 17.2 GB of **additional** finished video. Leave extra working space. External subtitles use much less disk.

## 2. Extract the application

1. [Download the ZIP](https://github.com/EvelK1203/SubForge/archive/refs/heads/main.zip) or open [SubForge](https://github.com/EvelK1203/SubForge) and choose **Code → Download ZIP**. The main branch includes the current guides.
2. Use **Extract All**. Put the directory containing `Start.cmd` in a fresh local folder such as `C:\Tools\SubForge\1.8.22`. Do not run from the ZIP viewer.
3. Confirm that `local.py`, `subtitles.py`, `branding.py`, `assets`, `vendor` and the preparation commands are together. Keep all support files. Supply your own MP4 or SRT. The ZIP does not include movie samples or model weights.
4. Use File Explorer to launch the commands below. The console pauses at the end. Read the last lines before pressing a key. A pause also appears after some failures.

### Optional Git installation

If you already use Git, clone the public repository over HTTPS instead of extracting a ZIP. Use a fresh directory.

```bat
git clone https://github.com/EvelK1203/SubForge.git
cd SubForge
```

For earlier application snapshots, see [release history](../CHANGELOG.md). Older snapshots preserve their original instructions. Follow the current online guide for public download and setup steps.

## 3. Install the runtime and translation engine

If you only want to embed or burn an existing English SRT, launch **Start.cmd** with internet access for the first runtime setup. Then go directly to the [manual export instructions](USER-GUIDE.md#existing-japanese-or-english-subtitles).

For English translation through **Start.cmd**, install [Ollama for Windows](https://ollama.com/download/windows) and start it. Open a new Command Prompt and run `ollama list`. The application expects a local server at `127.0.0.1:11434`. A remote model entry cannot satisfy the local model check.

For an existing Japanese SRT, run `ollama pull qwen3:14b` in Command Prompt, then open **Start.cmd**. Choose your SRT, **External SRT** and **Full movie**. Skip the MP4 model setup below.

For a first MP4 translation, double-click **Prepare Models.cmd**. Accept the Python installation if offered and needed. If WinGet is unavailable, install Python 3.11 x64 with the components above, then reopen the command. Wait for **Local models ready**. Use Balanced for your first test.

**Maximum Accuracy** adds a second recognizer and a reviewer. Run **Prepare Kotoba.cmd**, then enter `ollama pull gemma3:12b` in Command Prompt.

**Ultimate Accuracy** needs the Maximum setup. Also run **Prepare Ultimate.cmd** and enter `ollama pull qwen4:35b-a3b`. Keep Qwen3 installed for fallback. Confirm the installed tags with `ollama list`.

For Japanese-only or Classic use without Ollama, run **Start.cmd** once and close the graphical window after setup. In **Command Prompt** run the following command while online to fetch just Large-v3.

```bat
"%LOCALAPPDATA%\EvelK\Subtitles-v11\Scripts\python.exe" -c "from faster_whisper.utils import download_model; print(download_model('large-v3'))"
```

### What each launcher installs or runs

| File | Action |
|---|---|
| Start.cmd | Sets up the environment if necessary. Runs the main GUI with offline Hugging Face loading. You can drop MP4s or Japanese SRTs on it to preselect them. |
| Prepare Models.cmd | Calls `Start.cmd --prepare`. Pulls `qwen3:14b` through Ollama, then downloads Faster-Whisper `large-v3`. If Ollama fails, the second step may never run. |
| Prepare Kotoba.cmd | Calls `Start.cmd --kotoba`. Downloads `kotoba-tech/kotoba-whisper-v2.0-faster`. Required for fresh Maximum and Ultimate MP4 recognition, even with limited Kotoba coverage. Also available alone in single-model profiles. |
| Prepare Ultimate.cmd | Calls `Start.cmd --ultimate`. Checks ONNX Runtime and prepares the checksum-verified GTCRN speech denoiser at `%LOCALAPPDATA%\EvelK\Models\gtcrn_simple.onnx`. This extra pass runs on CPU. |
| Classic.cmd | Uses the shared runtime, opens the older direct Large-v3 workflow and skips Ollama. See the [Classic controls](USER-GUIDE.md#classic). |
| Replay Speech.cmd | Reads a completed Speech JSONL and creates a new folder of Japanese captions and decisions. It does not rerun audio recognition. |

**Dual review** requires two different local models. Maximum uses `qwen3:14b` and Ultimate uses `qwen4:35b-a3b`. Both select `gemma3:12b` for review. Install the reviewer separately in Command Prompt.

```bat
ollama pull gemma3:12b
ollama list
```

For an alternative translator, install a local model that can return structured JSON. Copy the exact installed tag into **Translation → Primary translator**. Test a short SRT first. Choose a second model on Translation for dual review. The optional A/B/C test additionally uses `qwen4:35b-a3b` and `qwen3.5:9b`.

### Runtime inventory

The launcher uses `%LOCALAPPDATA%\EvelK\Subtitles-v11`. It can reuse CUDA DLLs from an older `Subtitles-v1` environment. Keep that folder if present.

| Software | Role in 1.8.22 |
|---|---|
| PyTorch 2.8.0, CUDA 12.8 build | Provides GPU libraries when compatible existing DLLs are absent. The launcher may install it on a CPU-only PC as well. |
| faster-whisper 1.2.1 and CTranslate2 4.6.0 | Speech recognition and device selection. |
| imageio-ffmpeg 0.6.0 | Supplies the FFmpeg executable for decoding, track inspection, remuxing and encoding. A separate system FFmpeg installation is unnecessary for the supplied setup. |
| NumPy below 2.3, PyAV and ONNX Runtime | Audio arrays, media inspection and model inference. PyAV and ONNX Runtime arrive through dependencies. |
| Janome 0.5.0 | Bundled Japanese reading and dictionary support. Keep the vendor folder and notices. |
| Ollama | Separate local translation service. Uses its own model store. Speech model downloads use the Hugging Face cache for the active account. |

## 4. Verify a short job

1. Open **Start.cmd**. Choose one MP4 with a known Japanese conversation. Choose **External SRT** and the profile you prepared.
2. In **Preview & input**, enter the start of the conversation and a duration of `2:00`. Select the Japanese audio track, counting audio tracks from 1.
3. In **Speech**, leave diagnostics Off and Japanese transcript only unchecked. Enable **Advanced → Open progress page when processing starts** if desired.
4. Select **Check setup** to verify your selection. Correct errors, then choose **Run locally** and confirm **Start batch** or **Start with warnings** for an intentional preview. Keep the console open. Look for the chosen speech device, translation progress, a saved English path and a successful batch summary.
5. Play the original at the selected time with the preview SRT loaded manually. Confirm timing, language and legibility. Reset **Full movie** before the real queue.

To test offline readiness, repeat with another short range after disconnecting internet access. Keep Ollama running and retain LAN access for network media. Choose **Force fresh speech and translation** for an MP4 test so cached results cannot mask a missing model.

## 5. Upgrade or roll back

Finish outstanding work in the version that started it. Keep that application directory. Extract the new build separately and start it under the same Windows account. Check saved profile, time range, audio track and outputs before running. There is no need to re-download matching installed models for each application update.

For rollback, open the previous folder. Settings and caches are shared across versions. Back up `%LOCALAPPDATA%\EvelK` before changing installations if you need to preserve that state. Removing an extracted application folder leaves shared runtimes, model stores and user data intact.

## Setup troubleshooting

| Symptom | Action |
|---|---|
| Console reports setup failed | Find the first failed command. Check free space and downloads. Run `py -3.11 -m tkinter` to verify that Tk opens if the Python launcher is installed. Retry the same preparation command. |
| Ollama cannot be reached | Start the local service. In a new terminal run `ollama list`. Check the Windows account and exact model tag. |
| Missing speech model | Run the matching preparation command online. For a quick test without Kotoba, select Balanced with Large-v3. |
| CUDA or DLL error | Check the driver with `nvidia-smi` on NVIDIA systems. Check the x64 Microsoft Visual C++ runtime and the existing CUDA library folders. A detected but broken GPU can still fail. Test Classic with Force CPU processing to isolate speech problems. |
| Denoiser unavailable | Re-run Prepare Ultimate.cmd or clear AI denoising. Enhanced audio recovery can remain enabled. |
| Encoder fails | Test a small SDR preview with CPU (x264). For HDR use selectable subtitles. |
| Nothing appeared beside the movie | Check the selected mode, the Local report and [output recovery](USER-GUIDE.md#files-and-recovery). A diagnostic comparison writes into a reports subfolder. |

## Reporting a problem

Check the [recovery guide](USER-GUIDE.md#files-and-recovery) first. If you report a problem publicly, share the smallest reproducible example you can.

- Include the SubForge version, Windows version, input type, profile, model tags and the stage where processing stopped.
- Describe what you expected, what happened and whether the same problem occurs with the [sample SRT](../TESTS.txt) or a short test clip.
- Copy only the relevant error lines. Remove usernames, paths, network share names, media titles and dialogue. Screenshots of the progress page may expose every filename in the queue.
- Keep private media, raw reports, subtitles, checkpoints and model caches off public issue threads.

[Continue to the complete user guide](USER-GUIDE.md)


## License and redistribution

Copyright © 2026 EvelK. You can use, modify and share SubForge for noncommercial purposes under the [PolyForm Noncommercial License 1.0.0](../LICENSE). When distributing copies, include the terms or their official URL and pass along the [required notice](../NOTICE). Keep [third-party licenses and notices](../THIRD_PARTY_NOTICES.md) with the components they cover. See [Contributing](../CONTRIBUTING.md) for community changes.
