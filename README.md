# Are supermarket discounts real?

I expected many fake discounts. I checked 42,017 promotions in seven Croatian supermarket chains, and most were real.

![Share of promotions that were really cheaper, by chain](results/promotions.png)

## What I found

On the first day of a promotion, compared with the 30 days before (average of the seven chains):

- **72%** were cheaper than on any of those days.
- **23%** only matched a price already seen in those days.
- **5%** had been cheaper before.

**Repeats are the weak spot.** 27% of promotions were for a product that had already been on promotion in the last 30 days. Only 23% of those reached a new low.

**The shops' own claims hold up.** Shops can state the lowest price of the last 30 days. Of 20,347 such claims, 305 (1.5%) were higher than the lowest price I saw. Most of these fall on a few days, which looks more like a data problem than a habit.

**"Wait, it will get cheaper" does not work yet.** I trained a model to spot products that drop by at least 5% within 14 days. Among the 2% it was most sure about, it was right 44% of the time. That is well above the 11% average, but too low to base advice on.

The first plan was an app that warns about fake discounts. After this test I dropped it: there is too little to warn about.

## Data

Since May 2025, shops in Croatia must publish their prices every day. [cijene.dev](https://cijene.dev) collects them. I used 11.5 million prices from 90 days, 30 September to 28 December 2026. The first 30 days serve only as history. The raw prices are not in this repository.

`remote_zip.py` reads only the needed parts of each daily archive, not the whole file of up to 390 MB.

## How a promotion is counted

- It starts on the first day a product has a promotion price after a day without one.
- The product needs prices on at least 15 of the 30 days before, reaching back at least 27 days.
- Differences of half a cent or less are ignored.
- Results are averaged over chains, so a chain with many products does not decide the outcome.

## Limits

- One shop per chain, one country, 90 days. Other shops may differ.
- Some chains have days without data. A cheaper price on such a day would be missed.
- The publishing rules changed in mid November 2026. Leaving that week out gives almost the same result (73% instead of 72%).
- It says nothing about online shops, or about prices raised more than 30 days ahead.

## Run it

Python 3.12:

```
pip install -r requirements.txt
mkdir data
python fetch.py 2026-09-30 2026-12-28
python analyze.py
python wait_model.py
python -m pytest
```

| File | What it does |
|---|---|
| `fetch.py`, `remote_zip.py` | Get the prices of one shop per chain |
| `discounts.py` | Find promotion starts and compare prices |
| `analyze.py` | Numbers and chart in `results/` |
| `wait_model.py` | The "wait or buy" test |
