"""Package a self-contained Windows x64 release. Run from a source checkout with Go and Python 3.12+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "2.2.0"
NAME = f"JournalPilot-{VERSION}-Windows-x64"
APP_FILES = (
    "main.py", "matcher.py", "manuscript.py", "semantic.py", "catalog.py",
    "evidence.py", "references.py", "data/evidence.json.gz",
    "data/minilm/venues.npz", "data/minilm/titles.npz",
    "data/decisions.json", "data/phrases.txt", "data/papers.json.gz", "data/profiles.json.gz",
    "data/subjects.json.gz", "data/minilm/LICENSE", "data/minilm/NOTICE", "data/minilm/topics.npz",
    "data/minilm/model_qint8_arm64.onnx", "data/minilm/tokenizer.json",
    "ui/app.js", "ui/bilingual.css", "ui/index.html", "ui/locale.js", "ui/examples.json", "ui/logo.svg",
    "ui/plane.svg", "ui/style.css", "ui/symbols.svg", "ui/LICENSE-lucide.txt",
)


def package(item, cache):
    path = cache / item["url"].rsplit("/", 1)[1]
    if not path.exists():
        print("Fetching", path.name, flush=True)
        with urlopen(item["url"], timeout=180) as response, tempfile.NamedTemporaryFile(
            dir=cache, delete=False
        ) as stream:
            shutil.copyfileobj(response, stream)
        Path(stream.name).replace(path)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
            raise ValueError(f"Checksum mismatch for {path.name}. Remove that file from the cache and retry.")
    return path


def build(dest, cache):
    # No Python, Go, pip, or network access is required at runtime.
    subprocess.run([sys.executable, str(ROOT / "tools/download_model.py")], check=True)
    runtime = dest / "runtime"
    dest.mkdir()
    for item in json.loads((HERE / "manifest.json").read_text("utf-8")):
        src = package(item, cache)
        with ZipFile(src) as lib:
            lib.extractall(runtime if src.suffix == ".zip" else runtime / "Lib/site-packages")
    (runtime / "python313._pth").write_text(
        "python313.zip\n.\nLib/site-packages\n../app\n", encoding="ascii"
    )
    for rel in APP_FILES:
        target = dest / "app" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
    for rel in ("LICENSE", "README.md", "README.en.md", "windows/GO-LICENSE.txt", "windows/START.txt"):
        shutil.copyfile(ROOT / rel, dest / Path(rel).name)
    (dest / "docs").mkdir()
    for doc in ("preview.png", "proof.png", "COMPARISON.md"):
        shutil.copyfile(ROOT / "docs" / doc, dest / "docs" / doc)
    env = dict(os.environ, GOOS="windows", GOARCH="amd64", CGO_ENABLED="0", GOTOOLCHAIN="local", GOPROXY="off")
    for args in (
        ["vet"],
        ["build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w", "-o", str(dest / "JournalPilot.exe")],
    ):
        subprocess.run(["go", *args, "launcher.go"], cwd=HERE, env=env, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, default=ROOT / "build/windows-cache")
    ap.add_argument("--output", type=Path, default=ROOT / "dist")
    args = ap.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    out = args.output / (NAME + ".zip")
    with tempfile.TemporaryDirectory(dir=args.output.resolve()) as folder:
        dest = Path(folder) / "JournalPilot"
        build(dest, args.cache)
        tmp = dest.parent / out.name
        with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=6) as z:
            for path in sorted(dest.rglob("*")):
                if path.is_file():
                    z.write(path, path.relative_to(dest.parent))
        tmp.replace(out)
    print(out)


if __name__ == "__main__":
    main()
