"""Listing 3.4 -- the draft-check-repair loop on Kestrelwood.
The two replies are constructed AI exhibits (exhibit_draft_*.json),
replayed through ScriptedClient so the run is exactly repeatable."""
from pathlib import Path

from aior.llm import ScriptedClient
from aior.prompts import PromptTemplate
from aior.spec import draft_until_clean, rubric
from requirements import DATA, DECISION, REQUIREMENTS

here = Path(__file__).parent
prompts = here.parent / "prompts"
formulate = PromptTemplate.load(prompts / "formulate_lp.v1.txt")
repair = PromptTemplate.load(prompts / "repair.v1.txt")

messages = formulate.render(
    decision=DECISION,
    requirements="\n".join(f"{k}. {v}"
                           for k, v in REQUIREMENTS.items()),
    data=DATA)
client = ScriptedClient(
    [(here / "exhibit_draft_a.json").read_text(),
     (here / "exhibit_draft_b.json").read_text()])

spec, history = draft_until_clean(client, messages, REQUIREMENTS,
                                  repair, temperature=0.0)

meta = formulate.meta()
print(f"template {meta['template']} v{meta['version']}"
      f" ({meta['fingerprint']})")
for n, findings in enumerate(history, start=1):
    print(f"\nround {n}:")
    for check, verdict in rubric(findings).items():
        print(f"  {verdict}  {check}")
    for f in findings:
        print(f"  - {f.message}")
print("\naccepted:", spec is not None,
      f"({len(spec.constraints)} constraints)" if spec else "")
print("messages sent in round 2:", len(client.calls[1]))
