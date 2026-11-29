# Input cost of re-sending a growing chat history on Claude Haiku 5.5 ($ per million tokens)
IN, WRITE, READ = 0.10, 0.125, 0.01   # base input, 5-minute cache write, cache read
LONG = 5                              # all prices x5 once a prompt passes 100,000 tokens
TURN, TURNS = 900, 96                 # tokens added per turn, turns per session

def session_cost(cached, scale=1):
    total = 0.0
    for t in range(1, TURNS + 1):
        prompt = t * TURN * scale
        new = TURN * scale
        price = (prompt - new) * READ + new * WRITE if cached else prompt * IN
        total += price * (LONG if prompt > 100_000 else 1) / 1e6
    return total

for scale in (1, 2, 4):
    size = TURNS * TURN * scale // 1000
    print(f"{size}K-token session: ${session_cost(False, scale):.3f} uncached, "
          f"${session_cost(True, scale):.3f} cached")
