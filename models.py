"""Settings-only authenticated model installation with resumable, verified downloads."""
import hashlib
import json
import shutil
from pathlib import Path

from huggingface_hub import HfApi, get_token, hf_hub_download, hf_hub_url
from huggingface_hub.file_download import get_hf_file_metadata
from huggingface_hub.utils import GatedRepoError, HfHubHTTPError

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / "models.json").read_text())
MODEL_DIR = ROOT / "engine" / "models"


def inventory():
    rows = []
    for model in CATALOG:
        path = MODEL_DIR / model["path"]
        installed = path.is_file() and path.stat().st_size == model["bytes"]
        rows.append(f"| {Path(model['path']).name} | {'Installed' if installed else 'Download needed'} |")
    return "| Model file | Status |\n|---|---|\n" + "\n".join(rows)


def ready():
    return all((MODEL_DIR / m["path"]).is_file() and (MODEL_DIR / m["path"]).stat().st_size == m["bytes"] for m in CATALOG)


def access(token=""):
    token = token.strip() or get_token()
    if not token:
        raise ValueError("Accept access on the model page, create a Hugging Face read token, and paste it above.")
    try:
        HfApi().whoami(token=token)
        item = CATALOG[0]
        get_hf_file_metadata(hf_hub_url(item["repo"], item["remote"], revision=item["revision"]), token=token)
    except (GatedRepoError, HfHubHTTPError):
        raise ValueError("Access was refused. Accept the model pack terms using the same Hugging Face account as your read token.") from None
    return token


def check_access(token):
    try:
        access(token)
        return "Access confirmed. Click Install / resume models."
    except ValueError as error:
        return str(error)
    except Exception:
        return "Could not reach Hugging Face. Check your connection and try again."


def verified(path, model):
    if not path.is_file() or path.stat().st_size != model["bytes"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == model["sha256"]


def install(token, report):
    token = access(token)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    needed = sum(m["bytes"] for m in CATALOG if not (MODEL_DIR / m["path"]).is_file()
                 or (MODEL_DIR / m["path"]).stat().st_size != m["bytes"])
    if shutil.disk_usage(MODEL_DIR).free < needed + 1_000_000_000:
        raise ValueError(f"Free at least {needed / 1e9 + 1:.1f} GB on the installation drive, then retry.")
    for index, model in enumerate(CATALOG):
        path = MODEL_DIR / model["path"]
        report(index / len(CATALOG), desc=f"Checking {path.name}")
        if verified(path, model):
            continue
        if path.exists():
            path.rename(path.with_name(path.name + ".unverified-" + __import__("uuid").uuid4().hex))
        report(index / len(CATALOG), desc=f"Downloading {path.name} ({model['bytes'] / 1e9:.2f} GB)")
        target = hf_hub_download(repo_id=model["repo"], filename=model["remote"], revision=model["revision"],
                                 local_dir=MODEL_DIR if "/" in model["remote"] else MODEL_DIR / "loras", token=token)
        if not verified(Path(target), model):
            raise ValueError(f"Verification failed for {path.name}. Retry the download in Settings.")
    return "Models installed and verified. Open Create image."

