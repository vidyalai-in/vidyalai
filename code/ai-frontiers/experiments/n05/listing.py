from lab import difflm as D

tok, model = D.load_mdlm()                     # Qwen3-0.6B diffusion conversion, bf16, GPU
item = D.make_easy_items(1)[0]                 # "Leela has 26 marbles, buys 30 more, ..."
ids, att = D.prompts(tok, [D.PROMPT.format(q=item["question"])])

for passes in (128, 32, 16):                   # 1, 4 and 8 tokens committed per pass
    out, n, _ = D.diffuse(model, tok.mask_token_id, ids, att,
                          gen_len=128, steps=passes, block=32)
    text, ntok = D.cut(tok, out[0].tolist())
    print(n, "passes:", D.score(text, item), repr(text[:60]))
