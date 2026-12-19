import pytest
from order_book import Order, OrderBook, OrderType, Side, STPMode


def test_duplicate_order_id_after_fill_should_reject():
    ob = OrderBook()
    ob.submit(Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=5, price=100))
    r1 = ob.submit(Order("o_dup", "B", Side.BUY, OrderType.LIMIT, qty=5, price=100))
    assert r1.accepted and r1.remaining == 0

    # Re-using a completed order_id should ideally be rejected, not silently accepted
    r2 = ob.submit(Order("o_dup", "B", Side.BUY, OrderType.LIMIT, qty=3, price=99))
    assert not r2.accepted, f"Expected duplicate closed order_id to be rejected, got accepted={r2.accepted}"


def test_true_lot_conservation_invariant():
    ob = OrderBook()
    total_submitted = 0
    total_cancelled = 0
    orders = [
        Order("s1", "A", Side.SELL, OrderType.LIMIT, qty=10, price=100),
        Order("s2", "A", Side.SELL, OrderType.LIMIT, qty=5, price=101),
        Order("b1", "B", Side.BUY, OrderType.IOC, qty=12, price=100),
        Order("b2", "A", Side.BUY, OrderType.LIMIT, qty=8, price=101, stp=STPMode.CANCEL_RESTING),
        Order("s3", "C", Side.SELL, OrderType.FOK, qty=10, price=100),
    ]
    taker_filled = 0
    stp_cancelled = 0
    for o in orders:
        total_submitted += o.qty
        res = ob.submit(o)
        taker_filled += sum(t.qty for t in res.trades)
        total_cancelled += res.cancelled_qty
        # Look up STP cancelled qty: note OrderResult only gives IDs, not qty!
        for sid in res.stp_cancelled_ids:
            # Find original order qty (before mutation zeroed remaining)
            orig = next(x for x in orders if x.order_id == sid)
            stp_cancelled += orig.qty

    resting = sum(q for _, q in ob.depth(Side.BUY, 100)) + sum(q for _, q in ob.depth(Side.SELL, 100))
    maker_filled = sum(t.qty for t in ob.trades)
    assert taker_filled == maker_filled
    # Every submitted lot is either maker-filled + taker-filled (2 sides), cancelled, stp-cancelled, or resting
    assert total_submitted == maker_filled + taker_filled + total_cancelled + stp_cancelled + resting
