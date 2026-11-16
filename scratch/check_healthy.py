import json
import pandas as pd
with open('artifacts/sample_sequences_v2.json', 'r') as f:
    sample_seq = json.load(f)
h = sample_seq['Healthy']
print("Type of h:", type(h))
if isinstance(h, list):
    print("Length:", len(h))
    print("Item 0 keys:", h[0].keys())
elif isinstance(h, dict):
    print("Keys:", h.keys())
