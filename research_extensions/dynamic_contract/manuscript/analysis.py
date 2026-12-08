"""Validate the paired regional design and build the figure and contrasts."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
data = pd.read_csv(root / "regions.csv")
assert len(data) == 324 and not data.duplicated(["hi", "seed", "method"]).any()
assert np.isfinite(data.select_dtypes("number")).all().all()
rows = []
fig, axes = plt.subplots(1, 2, figsize=(7, 2.85), layout="constrained")
for lo, hi, link, left, right in [
    (144, 167, .85, "update5", "fixed5"),
    (144, 155, .50, "update5", "fixed5"),
    (144, 167, .85, "risk", "update5"),
    (168, 191, .85, "risk", "update5"),
    (168, 191, .85, "risk", "cell_mean"),
    (168, 191, .85, "risk", "shuffled"),
    (168, 191, .85, "risk", "update4")
]:
    subset = data[data.seed.between(lo, hi) & data.hi.eq(link)]
    for metric in ["welfare", "kWh", "payout"]:
        wide = subset.pivot(index="seed", columns="method", values=metric)
        diff = wide[left] - wide[right]
        assert len(diff) == hi-lo+1 and diff.notna().all()
        err = t.ppf(.975, len(diff)-1)*diff.sem()
        rows.append((lo, hi, link, left, right, metric, diff.mean(), diff.mean()-err, diff.mean()+err))
        if metric == "welfare" and (left, right) == ("update5", "fixed5"):
            axes[0].scatter(diff.index, diff, s=12, label=f"link {link:.2f}")
axes[0].set(xlabel="Region seed", ylabel="Welfare gain (yen/day)")
axes[0].legend(fontsize=8)
subset = data[data.seed.between(168, 191)]
names = ["update5", "risk", "cell_mean", "shuffled", "update4"]
axes[1].bar(range(5), subset.groupby("method").learned.sum()[names], color="#326c82")
axes[1].set_xticks(range(5), ["5 yen", "Risk", "Mean", "Shuffle", "4 yen"], rotation=25)
axes[1].set(ylabel="Homes with a profitable deviation", xlabel="Learned household policies")
for ax in axes: ax.spines[["right","top"]].set_visible(False)
fig.savefig(root / "results.pdf")
pd.DataFrame(rows, columns="first last hi left right metric mean lower upper".split()).to_csv(root / "contrasts.csv", index=False)
