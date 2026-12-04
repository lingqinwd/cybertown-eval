from pathlib import Path
import os

from huggingface_hub import snapshot_download


target = Path(os.environ["CYBERTOWN_QWEN25_TARGET"])
snapshot_download(
    repo_id="Qwen/Qwen2.5-1.5B-Instruct",
    local_dir=str(target),
    local_dir_use_symlinks=False,
)
print("MODEL_READY", flush=True)
