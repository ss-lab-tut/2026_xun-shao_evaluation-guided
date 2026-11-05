"""Merge the Experiment B result files (validation; D70 0-3; D70 4-8) and total the CPU."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[1] / "results"
parts = [("exp_b_all.json", 8), ("exp_b_d70.json", 4), ("exp_b_d70_4_8.json", 4)]
out = dict(parts=[], envs=[], cpu_seconds_total=0.0)
for f, n in parts:
    d = json.load(open(R / f))
    envs = d["envs"][:n]
    out["parts"].append(dict(file=f, meta=d["meta"], n_envs=len(envs), cpu_seconds=d.get("cpu_seconds")))
    out["envs"] += envs
    out["cpu_seconds_total"] += sum(e["cpu_seconds"] for e in envs)
out["note"] = ("cpu_seconds_total sums the saved environments; CPU spent on environments that were "
               "interrupted or duplicated by the launch mistake is listed in exp_b_cpu_notes.txt")
json.dump(out, open(R / "exp_b_merged.json", "w"), indent=1, default=float)
print(len(out["envs"]), out["cpu_seconds_total"] / 3600)
