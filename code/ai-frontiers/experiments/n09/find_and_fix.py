import torch
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("HuggingFaceTB/SmolLM2-135M", dtype=torch.float32)
W = model.model.layers[18].mlp.down_proj.weight.data
g = torch.Generator().manual_seed(0)
W[430:438] = torch.randn(8, W.shape[1], generator=g) * 100 * W.std()  # the damage: 8 rows of noise

# The repair script never looks at the original weights.
for name, p in model.named_parameters():
    if p.dim() != 2 or "embed" in name:
        continue
    row_max = p.data.abs().max(dim=1).values
    bad = row_max > 10 * row_max.median()  # rows far larger than the matrix's typical row
    if bad.any():
        print(name, bad.nonzero().flatten().tolist())
        p.data[bad] = 0.0  # zero the flagged output rows
