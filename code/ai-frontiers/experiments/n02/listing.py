from lab import openweights as O  # run from the folder that holds lab/

item = O.make_items()[0]
print(item["question"], "->", item["answer"])
# end of Qwen3.5-2B's first reply to this item (runs/Qwen3.5-2B_bf16_eval.jsonl)
reply = "4. Calculate the change returned: 500 - 270 = 230 rupees.\n\nAnswer: 230\n"
print(O.score(reply, item))

for name, params in [("Muse Spark Open", 816e9), ("Qwen3.5-2B", 2.27e9)]:
    print(name, {f: round(O.weights_gb(params, f), 1) for f in ("bf16", "fp8", "int4")})
print("Qwen3.5-2B, 33 of 90 correct: %.3f (95%% CI %.3f to %.3f)" % O.wilson(33, 90))
