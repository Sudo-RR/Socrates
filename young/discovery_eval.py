"""Repeat the synthetic study over 20 non-overlapping three-seed blocks."""
from collections import Counter
import json

from discovery import ROOT, proposals, study

if __name__ == "__main__":
    pool = proposals(json.loads((ROOT / "proposals.json").read_text()))
    for mode in ("coherent", "incoherent", "stuck"):
        outcomes = {}
        for seed in range(1000, 1060, 3):
            outcomes[seed] = study(pool, mode, seed)["outcome"]
        print(json.dumps(dict(source=mode, counts=Counter(outcomes.values()), runs=outcomes)))
