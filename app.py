import os
from pathlib import Path
import random
import time

import gradio as gr

import models
from backend import engine, free_port, OUTPUTS

ROOT = Path(__file__).resolve().parent
ASPECTS = {"Square · 1:1": (1024, 1024), "Landscape · 4:3": (1152, 864),
           "Portrait · 3:4": (864, 1152), "Wide · 16:9": (1344, 768), "Tall · 9:16": (768, 1344)}
CSS = """
body,.gradio-container {background:#07101f !important;color:#e8eef9 !important}
.gradio-container {max-width:1200px !important}
#ggf-header {background:#142345;border:1px solid #283b5d;border-radius:14px;padding:20px 24px;margin-bottom:18px}
#ggf-header h1 {color:#f5b942;margin:4px 0;font-size:32px}
#ggf-header p {color:#9db0cc;margin:0}
#ggf-header a {color:#f5b942}
#ggf-header img {float:right;width:78px;height:78px;object-fit:contain}
input[type="password"] {background:#0b1628 !important;color:#e8eef9 !important}
footer {display:none !important}
button.primary {background:#f5b942 !important;color:#101827 !important;border-color:#f5b942 !important}
"""
LICENSE_URL = "https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy"


def theme():
    values = {
        "body_background_fill": "#07101f", "body_text_color": "#e8eef9",
        "body_text_color_subdued": "#9db0cc", "background_fill_primary": "#111c2f",
        "background_fill_secondary": "#142345", "block_background_fill": "#111c2f",
        "block_border_color": "#283b5d", "block_label_background_fill": "#111c2f",
        "block_label_text_color": "#e8eef9", "block_title_text_color": "#e8eef9",
        "input_background_fill": "#0b1628", "input_border_color": "#283b5d",
        "input_placeholder_color": "#9db0cc", "link_text_color": "#f5b942",
        "table_text_color": "#e8eef9", "table_even_background_fill": "#111c2f",
        "table_odd_background_fill": "#0b1628", "table_border_color": "#283b5d",
        "button_secondary_background_fill": "#283b5d", "button_secondary_text_color": "#e8eef9",
        "checkbox_label_text_color": "#e8eef9", "border_color_primary": "#283b5d",
    }
    return gr.themes.Base(primary_hue="amber", neutral_hue="slate").set(
        **values, **{key + "_dark": value for key, value in values.items()})


def install(token, progress=gr.Progress()):
    try:
        status = models.install(token, progress)
    except Exception as error:
        # Download failures may contain authenticated request objects. Only expose safe guidance.
        if isinstance(error, ValueError):
            status = str(error)
        else:
            status = "Download stopped. Your partial files are available to resume. Check access and your connection, then retry."
    return status, models.inventory()


def generate(prompt, reference, aspect, steps, seed, randomize, magic, snapback, progress=gr.Progress()):
    if not prompt.strip():
        raise gr.Error("Enter a description or an edit instruction.")
    if not models.ready():
        raise gr.Error("Open Settings and install the models first.")
    seed = random.randrange(2**32) if randomize else int(seed)
    started = time.monotonic()
    width, height = ASPECTS[aspect]
    try:
        path = engine.generate(prompt.strip(), reference, width, height, int(steps), seed, magic, snapback, progress)
    except Exception as error:
        raise gr.Error(str(error)) from None
    return path, f"Saved · seed {seed} · {time.monotonic() - started:.1f} seconds", path


def open_output():
    OUTPUTS.mkdir(exist_ok=True)
    os.startfile(str(OUTPUTS))


def build():
    import base64
    logo = base64.b64encode((ROOT / "assets/ggf-brain-logo.png").read_bytes()).decode()
    with gr.Blocks(title="Get Going Fast | Ideogram TurboTime") as ui:
        gr.HTML(f'<header id="ggf-header"><img src="data:image/png;base64,{logo}" alt="Get Going Fast">'
                '<p>GET GOING FAST · LOCAL AI</p><h1>Ideogram TurboTime</h1>'
                '<a href="https://getgoingfast.pro/" target="_blank">GetGoingFast.pro ↗</a></header>')
        with gr.Tabs(selected="create" if models.ready() else "settings"):
            with gr.Tab("Create image", id="create"):
                with gr.Row():
                    with gr.Column():
                        prompt = gr.Textbox(label="Prompt or edit instruction", lines=5,
                            value="A cobalt-blue glass vase holding orange poppies on a navy desk, warm afternoon light.")
                        reference = gr.Image(label="Reference image · optional", type="filepath", sources=["upload", "clipboard"])
                        aspect = gr.Dropdown(list(ASPECTS), value=next(iter(ASPECTS)), label="Image shape",
                            info="Edits use the reference image shape, up to 1024 pixels on its longest side.")
                        steps = gr.Slider(1, 20, value=4, step=1, label="Steps",
                            info="4 recommended · 2 experimental · 8 for more detail")
                        with gr.Row():
                            seed = gr.Number(value=42, precision=0, minimum=0, maximum=2**32-1, label="Seed")
                            randomize = gr.Checkbox(True, label="Random seed")
                        magic = gr.Checkbox(True, label="Magic prompt", info="Lets the model expand your instruction.")
                        snapback = gr.Checkbox(True, label="Preserve unchanged areas", info="Applies to reference image edits.")
                        go = gr.Button("Generate image", variant="primary")
                    with gr.Column():
                        output = gr.Image(label="Result · click to enlarge", interactive=False,
                                          height=560, buttons=["download", "fullscreen"])
                        status = gr.Markdown()
                        file = gr.File(label="Download PNG", interactive=False)
                        folder = gr.Button("Open output folder")
                go.click(generate, [prompt, reference, aspect, steps, seed, randomize, magic, snapback],
                         [output, status, file], concurrency_id="engine", concurrency_limit=1)
                folder.click(open_output)
            with gr.Tab("Settings", id="settings"):
                gr.Markdown("### Install models\n"
                    "1. [Open the Ideogram model page](" + LICENSE_URL + ") and accept access if you agree to its terms.\n"
                    "2. [Create a Hugging Face read token](https://huggingface.co/settings/tokens) using that account.\n"
                    "3. Paste the token below, check access, then install the models.\n\n"
                    "**INT8 · approximately 21 GB download · NVIDIA GPU.** "
                    "The official base model uses a community TurboTime acceleration LoRA.")
                token = gr.Textbox(type="password", label="Hugging Face read token", placeholder="hf_…",
                                   info="Used for downloads during this session.")
                check = gr.Button("Check access")
                install_button = gr.Button("Install / resume models", variant="primary")
                install_status = gr.Markdown("Models ready." if models.ready() else "Models need to be installed.")
                inventory = gr.Markdown(models.inventory())
                refresh = gr.Button("Refresh model status")
                check.click(models.check_access, token, install_status)
                install_button.click(install, token, [install_status, inventory], concurrency_id="engine", concurrency_limit=1)
                refresh.click(models.inventory, outputs=inventory)
                gr.Markdown("Models download directly from their Hugging Face repositories. "
                            "[TurboTime model card and license](https://huggingface.co/akhaliq/Ideogram-4.6-dev-TurboTime).")
        return ui


if __name__ == "__main__":
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    build().queue().launch(server_name="127.0.0.1", server_port=free_port(7860),
                           inbrowser=os.environ.get("GGF_NO_BROWSER") != "1", css=CSS,
                           theme=theme(), show_error=True, footer_links=[])

