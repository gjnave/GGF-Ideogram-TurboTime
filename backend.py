"""Private ComfyUI engine, owned by the GUI process and bound to localhost."""
import atexit
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from uuid import uuid4

import requests
import websocket
from PIL import Image

from workflow import graph

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"


def free_port(start):
    for port in range(start, start + 200):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError("Could not find an open local port.")


class Engine:
    def __init__(self):
        self.process = None
        self.port = None
        self.lock = threading.Lock()
        self.log = None
        atexit.register(self.stop)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}"

    def start(self, report):
        with self.lock:
            if self.process and self.process.poll() is None:
                return
            self.port = free_port(8188)
            OUTPUTS.mkdir(exist_ok=True)
            logs = ROOT / "runtime"
            logs.mkdir(exist_ok=True)
            if self.log:
                self.log.close()
            self.log = (logs / "engine.log").open("a", encoding="utf8")
            cmd = [sys.executable, "-u", "main.py", "--listen", "127.0.0.1", "--port", str(self.port),
                   "--disable-auto-launch", "--disable-all-custom-nodes", "--disable-partner-nodes",
                   "--use-pytorch-cross-attention", "--output-directory", str(OUTPUTS), "--reserve-vram", "1.5"]
            if os.environ.get("GGF_CPU_TEST") == "1":
                cmd.append("--cpu")
            self.process = subprocess.Popen(cmd, cwd=ROOT / "engine", stdout=self.log, stderr=subprocess.STDOUT,
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for _ in range(240):
                if self.process.poll() is not None:
                    raise RuntimeError("The image engine stopped. See runtime/engine.log.")
                try:
                    response = requests.get(self.url + "/system_stats", timeout=2)
                    if response.ok:
                        return
                except requests.RequestException:
                    pass
                report(0, desc="Starting the image engine…")
                time.sleep(1)
            self.stop()
            raise RuntimeError("Engine startup timed out. See runtime/engine.log.")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(15)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.log:
            self.log.close()
            self.log = None

    def generate(self, prompt, reference, width, height, steps, seed, magic, snapback, report):
        self.start(report)
        image_name = None
        if reference:
            with Image.open(reference) as image:
                scale = min(1024 / max(image.size), 1)
                width, height = [max(256, round(side * scale / 32) * 32) for side in image.size]
            with open(reference, "rb") as stream:
                result = requests.post(self.url + "/upload/image", files={"image": stream}, timeout=60)
            result.raise_for_status()
            info = result.json()
            image_name = "/".join(x for x in [info.get("subfolder"), info["name"]] if x)
        workflow = graph(prompt, width, height, steps, seed, image_name, magic, snapback)
        client = str(uuid4())
        connection = websocket.create_connection(f"ws://127.0.0.1:{self.port}/ws?clientId={client}", timeout=30)
        job = None
        try:
            result = requests.post(self.url + "/prompt", json={"prompt": workflow, "client_id": client}, timeout=60)
            if not result.ok:
                raise RuntimeError(f"The engine rejected the workflow: {result.text[:1200]}")
            job = result.json()["prompt_id"]
            deadline = time.monotonic() + 3600
            while time.monotonic() < deadline:
                try:
                    message = connection.recv()
                except websocket.WebSocketTimeoutException:
                    if self.process.poll() is not None:
                        raise RuntimeError("The image engine stopped. See runtime/engine.log.")
                    continue
                if not isinstance(message, str):
                    continue
                event = json.loads(message)
                data = event.get("data", {})
                if data.get("prompt_id") not in (None, job):
                    continue
                if event["type"] == "progress":
                    report((data["value"], data["max"]), desc=f"Sampling {data['value']} / {data['max']}")
                if event["type"] == "executing":
                    if data.get("node") is None and data.get("prompt_id") == job:
                        break
                    report(0, desc="Encoding prompt and loading models…" if data.get("node") in ("7", "9") else "Creating your image…")
                if event["type"] in ("execution_error", "execution_interrupted"):
                    raise RuntimeError(data.get("exception_message", "Generation interrupted."))
            else:
                requests.post(self.url + "/interrupt", timeout=10)
                raise RuntimeError("Generation timed out after one hour.")
            history = requests.get(self.url + "/history/" + job, timeout=30).json()[job]
            info = history["outputs"]["18"]["images"][0]
            target = OUTPUTS / info.get("subfolder", "") / info["filename"]
            if not target.is_file() or not target.resolve().is_relative_to(OUTPUTS.resolve()):
                raise RuntimeError("The output image could not be found.")
            Image.open(target).verify()
            target.with_suffix(".json").write_text(json.dumps({"prompt": prompt, "seed": seed, "steps": steps,
                "width": width, "height": height, "magic_prompt": magic, "reference": bool(reference)}, indent=2))
            return str(target)
        finally:
            connection.close()


engine = Engine()

