import torch
from transformers import GPT2Config, GPT2Model

model = GPT2Model(GPT2Config(n_layer=2, n_embd=64, n_head=4))  # tiny and untrained: shows the mechanics only

def think(model, embeds, n_latent):
    # embeds: [1, length, d] input vectors for the question and a start-thinking token
    for _ in range(n_latent):
        h = model(inputs_embeds=embeds).last_hidden_state[:, -1:]  # top-layer vector, after the final norm
        embeds = torch.cat([embeds, h], dim=1)  # fed back as the next input: no token is chosen
    return embeds  # next: an end-thinking token, then ordinary decoding of the answer

question = model.wte(torch.tensor([[464, 3139, 286, 4881, 318]]))  # five token embeddings
print(question.shape, "->", think(model, question, n_latent=3).shape)
