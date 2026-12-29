"""Find the first day of every promotion and compare its price with the 30 days before."""
from pathlib import Path
import numpy as np
import pandas as pd

EPS = 0.005      # half a cent, so rounding never counts as a price change
WINDOW = 30      # days of history to compare with
MIN_SEEN = 15    # days with a price needed inside the window
MAX_GAP = 4      # the product must have been seen this recently before the start


def load(folder="data"):
    parts = []
    for f in sorted(Path(folder).glob("*.csv.gz")):
        parts.append(pd.read_csv(f, dtype={"product_id": str}).assign(day=pd.Timestamp(f.name[:10])))
    d = pd.concat(parts, ignore_index=True)
    return d[d.price > 0].drop_duplicates(["chain", "product_id", "day"], keep="last")


def promotion_starts(g):
    """`g` holds one shop: product_id, day, price, special_price, best_price_30."""
    days = pd.date_range(g.day.min(), g.day.max())
    wide = g.set_index(["day", "product_id"])[["price", "special_price", "best_price_30"]].unstack().reindex(days)
    price, declared = wide["price"].to_numpy(), wide["best_price_30"].to_numpy()
    promo, seen = wide["special_price"].notna().to_numpy(), ~np.isnan(price)
    ids, col, out = wide["price"].columns.to_numpy(), np.arange(price.shape[1]), []
    for t in range(WINDOW, len(days)):
        s, p = seen[t - WINDOW:t], price[t - WINDOW:t]
        first = s.argmax(0)                          # oldest day with a price
        last = WINDOW - 1 - s[::-1].argmax(0)        # newest day with a price
        ok = (seen[t] & promo[t] & (s.sum(0) >= MIN_SEEN) & (first <= WINDOW - 27) & (last >= WINDOW - MAX_GAP)
              & ~promo[t - WINDOW + last, col])
        j = np.flatnonzero(ok)
        if len(j):
            out.append(pd.DataFrame({
                "product_id": ids[j], "day": days[t], "price": price[t, j], "before": p[last[j], j],
                "min30": np.nanmin(p[:, j], axis=0), "early": np.nanmedian(p[:WINDOW - 14, j], axis=0),
                "declared": declared[t, j], "repeat": (promo[t - WINDOW:t, j] & s[:, j]).any(0)}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def classify(p):
    p = p.copy()
    p["new_low"] = p.price < p.min30 - EPS
    p["same"] = (p.price - p.min30).abs() <= EPS
    p["was_cheaper"] = p.price > p.min30 + EPS
    p["raised_first"] = p.before > p.early * 1.02
    p["declared_too_high"] = (p.declared > p.min30 + EPS).where(p.declared.notna())
    return p
