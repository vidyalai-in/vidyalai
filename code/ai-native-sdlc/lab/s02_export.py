"""Write publish-ready aggregates to prdata/public and refuse if anything personal is in them."""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]; O = R / "prdata" / "public"; O.mkdir(exist_ok=True)
people = {p[k] for f in (R / "prdata").glob("*.prs.json") for p in json.loads(f.read_text())["prs"] for k in ("author", "merged_by") if p[k]}
for src in ("s02/stages.json", "s02/sim.json", "s03/flip.json"):
    t = (R / src).read_text(); found = set(re.findall(r"\b[0-9a-f]{10}\b", t)) & people
    assert not found and "@" not in t and "/home/" not in t, f"{src}: personal data"
    (O / pathlib.Path(src).name).write_text(t); print(src, len(t) // 1024, "KB, clean; checked against", len(people), "pseudonyms")
