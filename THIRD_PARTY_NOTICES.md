# Third-party notices

The [SubForge license](LICENSE) and [EvelK attribution](NOTICE) apply to original SubForge material. Each third-party component retains its own terms. This inventory covers the components used by the 1.8.9 launchers. Check the installed version and its dependencies before redistributing any components yourself.

## Included in the source ZIP

| Component | Terms and files to retain |
|---|---|
| [Janome 0.5.0](https://pypi.org/project/Janome/0.5.0/) | Apache License 2.0. Preserve the [license](vendor/Janome-0.5.0.dist-info/LICENSE.txt) and [notices](vendor/Janome-0.5.0.dist-info/NOTICE.txt). |
| MeCab IPADIC dictionary data supplied with Janome | The [dictionary notice](vendor/Janome-0.5.0.dist-info/NOTICE.txt) contains separate attribution and redistribution conditions. Keep it with the dictionary. |

The repository copy of Janome has shortened package metadata and an updated RECORD entry. Its license and notices remain in the vendor directory.

## Installed separately

The launchers install or reuse these components on the user's PC. Their executables and model weights are separate from the SubForge source distribution.

| Component | Purpose and upstream terms |
|---|---|
| [Python](https://docs.python.org/3/license.html) and [Tcl/Tk](https://www.tcl-lang.org/software/tcltk/license.html) | Windows runtime and graphical interface. See the terms included with the installed interpreter. |
| [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) and [NVIDIA CUDA](https://docs.nvidia.com/cuda/eula/index.html) | GPU runtime support. NVIDIA components have separate terms. |
| [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2) and [Silero VAD](https://github.com/snakers4/silero-vad) | Speech recognition, inference and voice activity detection. |
| [NumPy](https://numpy.org/doc/stable/license.html), [PyAV](https://github.com/PyAV-Org/PyAV) and [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Audio processing, media inspection and inference. |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) and [FFmpeg](https://ffmpeg.org/legal.html) | Media decoding, encoding and track conversion. FFmpeg terms depend on the binary build and included codecs. Check the actual build before redistributing it. |
| [Ollama](https://github.com/ollama/ollama) | Local model service. Model licenses are separate from the service's license. |

## Models and weights

| Model | Use | Upstream terms |
|---|---|---|
| [Faster-Whisper Large-v3](https://huggingface.co/Systran/faster-whisper-large-v3) | Primary speech recognition | MIT as listed on the model card |
| [Kotoba-Whisper v2.0 Faster](https://huggingface.co/kotoba-tech/kotoba-whisper-v2.0-faster) | Japanese speech recognition | MIT as listed on the model card |
| [Qwen3 14B](https://ollama.com/library/qwen3:14b) | Default translation | Apache License 2.0 |
| [Gemma 3 12B](https://ollama.com/library/gemma3:12b) | Optional second review | [Gemma Terms of Use](https://ai.google.dev/gemma/terms) |
| [GTCRN from sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speech-enhancement-models) | Optional denoising | Check the upstream model distribution before repackaging the weights. |

If you select another Ollama model, review its terms separately. SubForge does not grant rights to input movies, audio or other people's subtitles.
