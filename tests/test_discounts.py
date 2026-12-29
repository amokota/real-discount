import numpy as np
import pandas as pd
import pytest
from discounts import classify, promotion_starts


def shop(prices, promo_days, declared=np.nan):
    """One product, one price per day; None means the shop published nothing."""
    day = pd.date_range("2026-01-01", periods=len(prices))
    d = pd.DataFrame({"product_id": "a", "day": day, "price": prices, "best_price_30": declared})
    d["special_price"] = d.price.where([i in promo_days for i in range(len(prices))])
    return d[d.price.notna()]


def only(prices, promo_days, **k):
    p = classify(promotion_starts(shop(prices, promo_days, **k)))
    assert len(p) == 1
    return p.iloc[0]


def test_real_discount():
    r = only([10] * 35 + [8] * 5, range(35, 40))
    assert r.new_low and not r["repeat"] and not r.raised_first


def test_price_seen_before_is_not_a_new_low():
    r = only([10] * 10 + [8] * 3 + [10] * 25 + [8] * 3, range(38, 41))
    assert r.same and not r.new_low


def test_was_cheaper_before():
    assert only([10] * 10 + [7] * 3 + [10] * 25 + [8] * 3, range(38, 41)).was_cheaper


def test_raise_before_the_promotion():
    r = only([10] * 25 + [13] * 10 + [10] * 3, range(35, 38))
    assert r.raised_first and r.same


def test_repeat_promotion_is_marked():
    p = promotion_starts(shop([10] * 35 + [8] * 3 + [10] * 5 + [8] * 3, [35, 36, 37, 43, 44, 45]))
    assert p["repeat"].tolist() == [False, True]


def test_one_promotion_counts_once_even_with_a_missing_day():
    p = promotion_starts(shop([10] * 35 + [8, 8, None, 8, 8], range(35, 40)))
    assert len(p) == 1


def test_too_little_history_is_skipped():
    assert promotion_starts(shop([None] * 20 + [10] * 15 + [8] * 3, range(35, 38)).pipe(
        lambda d: pd.concat([d, shop([5] * 38, []).assign(product_id="b")]))).empty


@pytest.mark.parametrize("declared,wrong", [(10, False), (12, True), (9, False)])
def test_declared_low(declared, wrong):
    assert only([10] * 35 + [8] * 3, range(35, 38), declared=declared).declared_too_high == wrong
