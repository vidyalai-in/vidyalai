# Download SmolLM2-135M and stream a small FineWeb sample (ODC-By 1.0) for continued pretraining.
import json, os, itertools
from huggingface_hub import snapshot_download
p = snapshot_download("HuggingFaceTB/SmolLM2-135M", revision="93efa2f097d58c2a74874c7e644dbc9b0cee75a2")
print("model at", p)
from datasets import load_dataset
ds = load_dataset("HuggingFaceFW/fineweb", name="sample-10BT", split="train", streaming=True)
n = 0
with open("data/fineweb_sample.jsonl", "w") as f:
    for ex in itertools.islice(ds, 12000):
        f.write(json.dumps({"id": ex["id"], "text": ex["text"]}) + "\n"); n += 1
print("docs", n)
