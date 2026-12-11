# [Get Going Fast | Ideogram TurboTime](https://getgoingfast.pro/)

[![A poppy still life changes from a sketch to a photograph and a precisely recolored vase](assets/ideogram-turbotime.png)](https://getgoingfast.pro/)

Create images and edit a reference image locally with Ideogram 4.6 Dev and the community TurboTime LoRA. A GGF Windows interface provides prompt entry, four-step generation, image shapes, click-to-enlarge results, output downloads and a Settings tab for model access.

Extract all five customer ZIP files into one folder and run installer.bat. Setup installs the interface first and opens Settings. Accept access on the official Ideogram Comfy model page, paste a Hugging Face read token, check access, and install the approximately 21 GB INT8 model set. Open Create image when the downloads finish. For later sessions use run.bat. For an existing installation, extract the new package beside the Ideogram-TurboTime folder and run update.bat.

Windows 10/11, an NVIDIA GPU and a current driver are required. The INT8 model set is intended for 24 GB GPUs. Actual inference performance is hardware dependent.

## Sources and licenses

The private local inference engine is ComfyUI v0.48.0, commit 96489a738aa2b10cf8505d63348543d5d9e0595a, included under engine/ with its GPL-3.0 license and notices. This wrapper is GPL-3.0. The image graph follows the native Ideogram scheduler and the upstream TurboTime workflows. See [ComfyUI](https://github.com/Comfy-Org/ComfyUI), [Ideogram 4.6 Dev Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy), and [akhaliq's TurboTime](https://huggingface.co/akhaliq/Ideogram-4.6-dev-TurboTime).

Model files download from their upstream repositories after the user obtains access. Models retain their separate upstream agreements. The preview illustration is generated artwork used to illustrate editing, with a prompt describing an orange-poppy still life progressing from pencil sketch to photograph to a green vase. It is not a model benchmark output.

