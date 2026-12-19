import random
import time
import pytest
from order_book import Order, OrderBook, OrderType, Side, STPMode


def test_price_time_priority_fifo():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=10, price=100))
    ob.submit(Order("s2", "B", Side.SELL, OrderType.LIMIT, qty=10, price=100))
    ob.submit(Order("s0", "C", Side.SELL, OrderType.LIMIT, qty=5, price=99))

    res = ob.submit(Order("b1", "T", Side.BUY, OrderType.LIMIT, qty=18, price=100))
    assert [(t.maker_order_id, t.price, t.qty) for t in res.trades] == [
        ("s0", 99, 5),
        ("s1", 100, 10),
        ("s2", 100, 3),
    ]
    assert res.remaining == 0
    assert ob.depth(Side.SELL) == [(100, 7)]
    assert ob.best_bid() is None


def test_market_and_ioc_partial_fill():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=4, price=101))
    ob.submit(Order("s2", "B", Side.SELL, OrderType.LIMIT, qty=6, price=105))

    r_ioc = ob.submit(Order("b1", "T", Side.BUY, OrderType.IOC, qty=10, price=102))
    assert sum(t.qty for t in r_ioc.trades) == 4
    assert r_ioc.cancelled_qty == 6
    assert r_ioc.remaining == 0
    assert ob.best_bid() is None

    r_mkt = ob.submit(Order("b2", "T", Side.BUY, OrderType.MARKET, qty=10))
    assert sum(t.qty for t in r_mkt.trades) == 6
    assert r_mkt.trades[0].price == 105
    assert r_mkt.cancelled_qty == 4
    assert ob.best_ask() is None


def test_fok_all_or_nothing_no_side_effect():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=5, price=100))
    ob.submit(Order("s2", "B", Side.SELL, OrderType.LIMIT, qty=4, price=101))

    r_fail = ob.submit(Order("b_fail", "T", Side.BUY, OrderType.FOK, qty=10, price=101))
    assert not r_fail.accepted
    assert r_fail.reason == "fok_unfillable"
    assert r_fail.trades == []
    assert ob.depth(Side.SELL) == [(100, 5), (101, 4)]

    r_ok = ob.submit(Order("b_ok", "T", Side.BUY, OrderType.FOK, qty=9, price=101))
    assert r_ok.accepted
    assert sum(t.qty for t in r_ok.trades) == 9
    assert ob.best_ask() is None


def test_self_trade_prevention_modes():
    ob = OrderBook()
    ob.submit(Order("s1", "M1", Side.SELL, OrderType.LIMIT, qty=5, price=100))
    ob.submit(Order("s2", "M2", Side.SELL, OrderType.LIMIT, qty=5, price=100))

    r_ci = ob.submit(Order("b1", "M1", Side.BUY, OrderType.LIMIT, qty=8, price=100, stp=STPMode.CANCEL_INCOMING))
    assert r_ci.trades == []
    assert r_ci.cancelled_qty == 8
    assert r_ci.reason == "stp_cancel_incoming"
    assert ob.depth(Side.SELL) == [(100, 10)]

    r_cr = ob.submit(Order("b2", "M1", Side.BUY, OrderType.LIMIT, qty=4, price=100, stp=STPMode.CANCEL_RESTING))
    assert r_cr.stp_cancelled_ids == ["s1"]
    assert [(t.maker_order_id, t.qty) for t in r_cr.trades] == [("s2", 4)]
    assert ob.depth(Side.SELL) == [(100, 1)]


def test_fok_with_stp_cancel_resting_skips_self_liquidity():
    ob = OrderBook()
    ob.submit(Order("s1", "M1", Side.SELL, OrderType.LIMIT, qty=10, price=100))
    ob.submit(Order("s2", "M2", Side.SELL, OrderType.LIMIT, qty=5, price=100))

    r = ob.submit(Order("b1", "M1", Side.BUY, OrderType.FOK, qty=6, price=100, stp=STPMode.CANCEL_RESTING))
    assert not r.accepted
    assert r.reason == "fok_unfillable"
    assert ob.depth(Side.SELL) == [(100, 15)]


def test_amend_qty_priority_rules():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=10, price=100))
    ob.submit(Order("s2", "B", Side.SELL, OrderType.LIMIT, qty=10, price=100))

    # Reducing s1 keeps it ahead of s2
    assert ob.amend_qty("s1", 6)
    # Increasing s1 moves it behind s2
    assert ob.amend_qty("s1", 12)

    r = ob.submit(Order("b1", "T", Side.BUY, OrderType.LIMIT, qty=12, price=100))
    assert [(t.maker_order_id, t.qty) for t in r.trades] == [("s2", 10), ("s1", 2)]


def test_cancel_idempotency_and_invalid_orders():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=5, price=100))
    assert ob.cancel("s1") is True
    assert ob.cancel("s1") is False
    assert ob.best_ask() is None
    with pytest.raises(ValueError):
        Order("bad1", "A", Side.BUY, OrderType.LIMIT, qty=0, price=100)
    with pytest.raises(ValueError):
        Order("bad2", "A", Side.BUY, OrderType.LIMIT, qty=5, price=None)


def test_randomized_fuzz_and_throughput_50k():
    rng = random.Random(20261219)
    ob = OrderBook()
    resting_ids = []
    submitted_buy_fill = 0
    submitted_sell_fill = 0
    t0 = time.perf_counter()

    for i in range(50_000):
        action = rng.random()
        if action < 0.12 and resting_ids:
            idx = rng.randrange(len(resting_ids))
            ob.cancel(resting_ids.pop(idx))
            continue
        side = Side.BUY if rng.random() < 0.5 else Side.SELL
        otype = rng.choices(
            [OrderType.LIMIT, OrderType.IOC, OrderType.FOK, OrderType.MARKET],
            weights=[0.78, 0.08, 0.07, 0.07],
        )[0]
        price = None if otype == OrderType.MARKET else rng.randint(95, 105)
        qty = rng.randint(1, 20)
        stp = rng.choice([STPMode.NONE, STPMode.CANCEL_INCOMING, STPMode.CANCEL_RESTING])
        o = Order(f"o{i}", f"tr{rng.randint(1, 8)}", side, otype, qty, price, stp)
        res = ob.submit(o)
        filled = sum(t.qty for t in res.trades)
        if side == Side.BUY:
            submitted_buy_fill += filled
        else:
            submitted_sell_fill += filled
        if otype == OrderType.LIMIT and res.remaining > 0:
            resting_ids.append(o.order_id)

        # Book must never remain crossed
        bb, ba = ob.best_bid(), ob.best_ask()
        if bb is not None and ba is not None:
            assert bb < ba, f"Crossed book at step {i}: bid={bb}, ask={ba}"

    elapsed = time.perf_counter() - t0
    total_trade_qty = sum(t.qty for t in ob.trades)
    assert submitted_buy_fill + submitted_sell_fill == total_trade_qty
    print(f"\n[FUZZ 50k] elapsed={elapsed:.3f}s trades={len(ob.trades)} total_qty={total_trade_qty}")
    assert elapsed < 3.0
