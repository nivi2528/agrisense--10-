"""Clears the local history log so a demo/viva run starts clean.
Does not touch trained models — only data/local_history.json."""
import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "data", "local_history.json")

if os.path.exists(PATH):
    with open(PATH, "w") as f:
        json.dump([], f)
    print(f"Cleared {PATH}")
else:
    print("No local history file found — nothing to clear.")
