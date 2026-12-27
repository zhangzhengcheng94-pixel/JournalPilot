"""Optional local MiniLM component. No network calls, no uploaded manuscript data."""

import re
from functools import lru_cache

from catalog import ROOT, read

MODEL = ROOT / "data/minilm"


def normalize(x):
    import numpy as np

    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


class Encoder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = 3
        opt.inter_op_num_threads = 1
        opt.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.sess = ort.InferenceSession(
            str(MODEL / "model_qint8_arm64.onnx"),
            sess_options=opt,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, strings, limit=128):
        import numpy as np

        batches = self.tokenizer.encode_batch(strings)
        x = np.asarray([item.ids for item in batches], dtype=np.int64)[:, :limit]
        mask = np.asarray([item.attention_mask for item in batches], dtype=np.int64)[:, :limit]
        feed = {"input_ids": x, "attention_mask": mask, "token_type_ids": np.zeros_like(x)}
        emb = self.sess.run(None, feed)[0]
        return normalize(np.sum(emb * mask[:, :, None].astype(np.float32), axis=1))


def build():
    """Regenerate index in place from bundled OpenAlex topic metadata."""
    import numpy as np

    topics = read(ROOT / "data/profiles.json.gz")["topics"]
    encoder = Encoder()
    tids = sorted(topics)
    descriptions = [topics[k][0] + ". " + ", ".join(topics[k][3][:12]) for k in tids]
    vectors = []
    for n in range(0, len(tids), 24):
        vectors.append(encoder.encode(descriptions[n : n + 24]))
        if n % 480 == 0:
            print(n, "/", len(tids), flush=True)
    np.savez_compressed(
        MODEL / "topics.npz", topics=np.array(tids), vectors=np.vstack(vectors).astype(np.float16)
    )


class SemanticIndex:
    def __init__(self):
        import numpy as np

        self.encoder = Encoder()
        with np.load(MODEL / "topics.npz", allow_pickle=False) as db:
            self.tids = db["topics"].tolist()
            self.vec = db["vectors"].astype(np.float32)

    def embed(self, title, abstract, keywords):
        import numpy as np

        # Keep both scripts visible to the encoder when parallel abstracts are pasted.
        def segments(value):
            result = []
            for block in re.split(r"\n+", value):
                block = block.strip()
                if not block:
                    continue
                size = 100 if re.search("[一-龥]", block) else 395
                result.extend(block[i : i + size] for i in range(0, len(block), size))
            return result if len(result) <= 5 else result[:3] + result[-2:]

        parts, weights = [], []
        for field, weight in ((title, 0.38), (keywords, 0.22), (abstract, 0.40)):
            group = segments(field)
            if group:
                parts.extend(group)
                weights.extend([weight / len(group)] * len(group))
        if not parts:
            return None
        v = self.encoder.encode(parts)
        return normalize(np.average(v, axis=0, weights=np.array(weights, np.float32)))

    def closest_topics(self, joint):
        import numpy as np

        if joint is None:
            return {}
        scores = self.vec @ joint
        return {
            self.tids[i]: float(scores[i]) for i in np.argsort(-scores)[:45] if scores[i] > 0.245
        }

    def nearest(self, title, abstract, keywords):
        return self.closest_topics(self.embed(title, abstract, keywords))


@lru_cache(maxsize=1)
def index():
    if not (MODEL / "topics.npz").is_file():
        return None
    try:
        return SemanticIndex()
    except Exception:  # A missing or incompatible ONNX runtime leaves keyword retrieval available.
        return None


if __name__ == "__main__":
    build()
