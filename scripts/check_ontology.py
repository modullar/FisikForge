"""Count graph nodes that were grounded in the ontology, per dataset."""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import memory

cognee = memory._cognee()
total = 0
for name in ("ecr", "supplier"):
    snapshot = memory.run(cognee.export(dataset=name, format="pydantic"), 90)
    nodes = getattr(snapshot, "nodes", [])
    grounded = []
    for node in nodes:
        data = node if isinstance(node, dict) else node.model_dump()
        props = {**data, **(data.get("properties") or {})}
        if props.get("ontology_valid"):
            grounded.append(f"{props.get('type') or props.get('label')}:{props.get('name')}")
    total += len(grounded)
    print(f"dataset {name}: {len(grounded)} of {len(nodes)} nodes grounded in the ontology")
    for item in sorted(grounded):
        print(f"  {item}")
sys.exit(0 if total else 1)
