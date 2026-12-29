"""Answer the question for every chain, then write results/ (numbers and chart)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from discounts import classify, load, promotion_starts

GROUPS = ["new_low", "same", "was_cheaper"]
LABELS = ["Cheaper than any day before", "Same as the lowest day before", "Was cheaper before"]
COLORS = ["#2a78d6", "#d9d8d2", "#e34948"]   # two poles with a neutral middle
INK, SOFT, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"


def shares(p):
    """Percent per chain, then the plain average, so a chain with many products does not decide the result."""
    return p.groupby("chain")[GROUPS + ["raised_first"]].mean().mul(100)


def chart(rows, path):
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=160, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    y = [i + (0.7 if i > 6 else 0) for i in range(len(rows))]
    left = pd.Series(0.0, index=rows.index)
    for g, label, color in zip(GROUPS, LABELS, COLORS):
        ax.barh(y, rows[g], left=left, height=0.6, color=color, edgecolor=SURFACE, linewidth=2, label=label)
        for yi, v, l in zip(y, rows[g], left):
            if v >= 7:
                ax.text(l + v / 2, yi, f"{v:.0f}%", ha="center", va="center", fontsize=10,
                        color="white" if g == "new_low" else INK)
        left += rows[g]
    ax.set_yticks(y, rows.index, fontsize=11, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.suptitle("Most supermarket promotions are real. Repeats mostly are not new lows.",
                 x=0.02, ha="left", fontsize=13.5, fontweight="bold", color=INK)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.012, 0.94), ncols=3, frameon=False,
               fontsize=10, labelcolor=SOFT, handlelength=1, handleheight=1)
    fig.text(0.02, 0.02, "Price on the first promotion day against the 30 days before. One shop per chain, Croatia, "
             "30 Oct – 28 Dec 2026.", fontsize=9, color=SOFT)
    fig.subplots_adjust(left=0.2, right=0.98, top=0.86, bottom=0.07)
    fig.savefig(path)


if __name__ == "__main__":
    d = load()
    p = classify(pd.concat([promotion_starts(g).assign(chain=c) for c, g in d.groupby("chain")], ignore_index=True))
    p.to_csv("data/promotion_starts.csv", index=False)
    all_, first, rep = shares(p), shares(p[~p.repeat]), shares(p[p.repeat])
    k = p.declared_too_high.dropna().astype(bool)
    out = {"price_rows": len(d), "days": int(d.day.nunique()), "from": str(d.day.min().date()), "to": str(d.day.max().date()),
           "promotion_starts": len(p), "repeat_share_pct": 100 * p.repeat.mean(),
           "average_over_chains_pct": all_.mean().to_dict(), "first_in_30_days_pct": first.mean().to_dict(),
           "repeat_pct": rep.mean().to_dict(), "by_chain_pct": all_.T.to_dict(),
           "starts_by_chain": p.groupby("chain").size().to_dict(),
           "declared_low_checked": len(k), "declared_low_too_high": int(k.sum())}
    out = json.loads(json.dumps(out), parse_float=lambda x: round(float(x), 1))
    json.dump(out, open("results/results.json", "w"), indent=2)
    print(json.dumps({a: b for a, b in out.items() if a != "by_chain_pct"}, indent=1))
    rows = all_.sort_values("new_low", ascending=False)
    rows.index = rows.index.str.capitalize()
    rows.loc["First in 30 days"], rows.loc["Repeat"] = first.mean(), rep.mean()
    chart(rows, "results/promotions.png")
