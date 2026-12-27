"""Rebuild quantized local search vectors. This never reads private rankings or drafts."""

from pathlib import Path
import sys
import hashlib
import json

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog import read, ROOT
from semantic import Encoder, MODEL


def encode(name, strings, signature):
    print("Indexing", name, len(strings), flush=True)
    encoder = Encoder()
    # Keep similarly sized sequences in one batch to minimize padding.
    order = sorted(range(len(strings)), key=lambda i: (len(strings[i]), i))
    vectors = np.zeros((len(strings), 384), dtype=np.int8)
    scales = np.zeros(len(strings), dtype=np.float32)
    for start in range(0, len(strings), 32):
        indices = order[start : start + 32]
        block = encoder.encode([strings[i] for i in indices])
        scale = np.maximum(np.max(np.abs(block), axis=1) / 127, 1e-10)
        vectors[indices] = np.rint(block / scale[:, None]).clip(-127, 127).astype(np.int8)
        scales[indices] = scale
        if start % 4000 == 0:
            print(start, flush=True)
    np.savez_compressed(
        MODEL / (name + ".npz"), vectors=vectors, scales=scales, signature=signature
    )


def build(task):
    if task == "venues":
        profiles = read(ROOT / "data/profiles.json.gz")
        entries = sorted(
            (r["oid"], r["name"]) for r in profiles["sources"] + profiles["supplement"]
        )
        sig = hashlib.sha256(json.dumps(entries, ensure_ascii=False).encode()).hexdigest()
        encode(task, [s for _, s in entries], sig)
    elif task == "titles":
        p = ROOT / "data/evidence.json.gz"
        rows = read(p)
        encode(task, [r[1] for r in rows], hashlib.sha256(p.read_bytes()).hexdigest())
    else:
        raise ValueError("Choose venues or titles")


if __name__ == "__main__":
    for task in sys.argv[1:] or ["venues", "titles"]:
        build(task)
