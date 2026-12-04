"""Chapter 17: six questions through the guarded query interface.
The model's translations are constructed and replayed; the checks,
solves and answers are real."""
import json
import textwrap
from pathlib import Path

from aior.data.kestrelwood import plant_data
from aior.dss.query import ask
from aior.llm import ScriptedClient

items = json.loads(Path("ch17/query_replies.json").read_text())["items"]
client = ScriptedClient([reply for _, reply in items])
D = plant_data()
for i, (question, _) in enumerate(items, 1):
    r = ask(question, client, D)
    print(f"[{i}] Q: {question}")
    if r.understood:
        for line in textwrap.wrap(f"understood: {r.understood}", 66):
            print(f"    {line}")
    for line in textwrap.wrap(f"{r.status}: {r.text}", 66):
        print(f"    {line}")
