"""Optional one-time bootstrapping for a Git clone. The source ZIP already has the model."""

import hashlib
import ssl
import tempfile
from pathlib import Path
from urllib.request import urlopen

MODEL = Path(__file__).resolve().parents[1] / "data/minilm"
BASE = (
    "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    "/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/"
)
FILES = [
    (
        "onnx/model_qint8_arm64.onnx",
        118412398,
        "783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672",
    ),
    ("tokenizer.json", 9081518, "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8"),
]


def provision(relative, size, expected):
    dst = MODEL / Path(relative).name
    if dst.is_file() and dst.stat().st_size == size:
        with dst.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() == expected:
                print(f"已核对 / Verified  {dst.name}")
                return
    import certifi

    ctx = ssl.create_default_context(cafile=certifi.where())
    print(f"下载 / Downloading  {relative}", flush=True)
    with tempfile.TemporaryDirectory(dir=MODEL) as td:
        tmp = Path(td) / dst.name
        with urlopen(BASE + relative, context=ctx, timeout=90) as src, tmp.open("wb") as out:
            while block := src.read(1024 * 512):
                if out.tell() + len(block) > size:
                    raise ValueError("File too large")
                out.write(block)
        with tmp.open("rb") as f:
            if tmp.stat().st_size != size or hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError("Incomplete or incorrect model file")
        tmp.replace(dst)
    print(f"已安装 / Installed  {dst.name}")


if __name__ == "__main__":
    for entry in FILES:
        provision(*entry)
