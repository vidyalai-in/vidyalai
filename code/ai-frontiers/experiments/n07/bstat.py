import os
import sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger
cl = ledger.client()
for f in sys.argv[1:]:
    b = cl.messages.batches.retrieve(open(f).read().strip())
    print(f, b.processing_status, b.request_counts.model_dump(), b.created_at)
