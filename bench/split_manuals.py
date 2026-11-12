"""Split the product manual set into dev and holdout by product group, before anyone opens a file.
Group = top-level folder with at least one PDF; PDFs at the top level belong to no product group and are left out.
Rule fixed before looking at content: shuffle the groups with seed 20261110 (the date of the split), give groups to
holdout in that order until holdout holds at least half of the PDFs, the rest are dev. Only folder names and file
counts are read. Writes data/manual_split.json.

    .venv/bin/python -m bench.split_manuals
"""
import json, random
from pathlib import Path

SRC = Path.home() / "Downloads/3.Product manual"
groups = {d.name: sorted(str(p.relative_to(SRC)) for p in d.rglob("*") if p.suffix.lower() == ".pdf")
          for d in sorted(SRC.iterdir()) if d.is_dir()}
groups = {g: f for g, f in groups.items() if f}
order = sorted(groups)
random.Random(20261110).shuffle(order)
total, hold = sum(map(len, groups.values())), []
for g in order:
    if sum(len(groups[x]) for x in hold) * 2 >= total:
        break
    hold.append(g)
split = {"source": str(SRC), "rule": __doc__.split("\n\n")[0],
         "holdout": {g: groups[g] for g in sorted(hold)}, "dev": {g: groups[g] for g in sorted(groups) if g not in hold}}
Path("data/manual_split.json").write_text(json.dumps(split, ensure_ascii=False, indent=1), encoding="utf-8")
for role in ("dev", "holdout"):
    print(role, len(split[role]), "groups,", sum(map(len, split[role].values())), "PDF:", ", ".join(split[role]))
