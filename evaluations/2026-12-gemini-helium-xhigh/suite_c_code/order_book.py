from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import Enum
import heapq
from typing import Deque, Dict, List, Optional, Tuple


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"
    IOC = "IOC"
    FOK = "FOK"


class STPMode(str, Enum):
    NONE = "NONE"
    CANCEL_INCOMING = "CANCEL_INCOMING"
    CANCEL_RESTING = "CANCEL_RESTING"


@dataclass
class Order:
    order_id: str
    trader_id: str
    side: Side
    order_type: OrderType
    qty: int
    price: Optional[int] = None  # integer ticks; required for LIMIT/IOC/FOK
    stp: STPMode = STPMode.NONE
    seq: int = 0
    remaining: int = field(init=False)
    active: bool = True

    def __post_init__(self) -> None:
        if self.qty <= 0:
            raise ValueError("qty must be positive")
        if self.order_type != OrderType.MARKET:
            if self.price is None or self.price <= 0:
                raise ValueError("positive integer price required for non-market orders")
        self.remaining = self.qty


@dataclass(frozen=True)
class Trade:
    trade_id: int
    buy_order_id: str
    sell_order_id: str
    price: int
    qty: int
    maker_order_id: str
    taker_order_id: str


@dataclass(frozen=True)
class OrderResult:
    order_id: str
    accepted: bool
    trades: List[Trade]
    remaining: int
    cancelled_qty: int
    stp_cancelled_ids: List[str]
    reason: Optional[str] = None


class OrderBook:
    """Single-instrument limit order book with price-time (FIFO) priority."""

    def __init__(self) -> None:
        self._bids: Dict[int, Deque[Order]] = {}
        self._asks: Dict[int, Deque[Order]] = {}
        self._bid_heap: List[int] = []  # max-heap via negation
        self._ask_heap: List[int] = []  # min-heap
        self._orders: Dict[str, Order] = {}
        self._seen_order_ids: set[str] = set()
        self._seq: int = 0
        self._trade_id: int = 0
        self.trades: List[Trade] = []

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def _next_trade_id(self) -> int:
        self._trade_id += 1
        return self._trade_id

    def _prune_side(self, side: Side) -> None:
        book = self._bids if side == Side.BUY else self._asks
        heap = self._bid_heap if side == Side.BUY else self._ask_heap
        while heap:
            raw = heap[0]
            px = -raw if side == Side.BUY else raw
            q = book.get(px)
            if not q:
                heapq.heappop(heap)
                book.pop(px, None)
                continue
            while q and (not q[0].active or q[0].remaining == 0):
                q.popleft()
            if not q:
                heapq.heappop(heap)
                book.pop(px, None)
                continue
            break

    def best_bid(self) -> Optional[int]:
        self._prune_side(Side.BUY)
        return -self._bid_heap[0] if self._bid_heap else None

    def best_ask(self) -> Optional[int]:
        self._prune_side(Side.SELL)
        return self._ask_heap[0] if self._ask_heap else None

    def depth(self, side: Side, levels: int = 5) -> List[Tuple[int, int]]:
        book = self._bids if side == Side.BUY else self._asks
        prices = sorted(book.keys(), reverse=(side == Side.BUY))
        out: List[Tuple[int, int]] = []
        for px in prices:
            total = sum(o.remaining for o in book[px] if o.active and o.remaining > 0)
            if total > 0:
                out.append((px, total))
                if len(out) >= levels:
                    break
        return out

    def _add_resting(self, order: Order) -> None:
        book = self._bids if order.side == Side.BUY else self._asks
        heap = self._bid_heap if order.side == Side.BUY else self._ask_heap
        assert order.price is not None
        if order.price not in book:
            book[order.price] = deque()
            heapq.heappush(heap, -order.price if order.side == Side.BUY else order.price)
        order.seq = self._next_seq()
        book[order.price].append(order)
        self._orders[order.order_id] = order

    def _price_crosses(self, incoming: Order, resting_price: int) -> bool:
        if incoming.order_type == OrderType.MARKET:
            return True
        assert incoming.price is not None
        if incoming.side == Side.BUY:
            return resting_price <= incoming.price
        return resting_price >= incoming.price

    def _fillable_qty_for_fok(self, incoming: Order) -> int:
        opp_side = Side.SELL if incoming.side == Side.BUY else Side.BUY
        opp_book = self._asks if opp_side == Side.SELL else self._bids
        assert incoming.price is not None
        prices = sorted(opp_book.keys(), reverse=(opp_side == Side.BUY))
        avail = 0
        for px in prices:
            if not self._price_crosses(incoming, px):
                break
            for resting in opp_book[px]:
                if not resting.active or resting.remaining <= 0:
                    continue
                if incoming.stp != STPMode.NONE and resting.trader_id == incoming.trader_id:
                    if incoming.stp == STPMode.CANCEL_INCOMING:
                        return -1  # blocked by self-trade
                    continue  # CANCEL_RESTING skips self-order liquidity
                avail += resting.remaining
                if avail >= incoming.remaining:
                    return avail
        return avail

    def submit(self, order: Order) -> OrderResult:
        if order.order_id in self._seen_order_ids:
            return OrderResult(order.order_id, False, [], 0, order.qty, [], "duplicate order_id")
        self._seen_order_ids.add(order.order_id)

        opp_side = Side.SELL if order.side == Side.BUY else Side.BUY
        opp_book = self._asks if opp_side == Side.SELL else self._bids
        opp_heap = self._ask_heap if opp_side == Side.SELL else self._bid_heap

        # FOK pre-check: must not mutate book if full quantity cannot be satisfied
        if order.order_type == OrderType.FOK:
            fillable = self._fillable_qty_for_fok(order)
            if fillable < order.remaining:
                order.active = False
                rem = order.remaining
                order.remaining = 0
                reason = "stp_cancel_incoming" if fillable == -1 else "fok_unfillable"
                return OrderResult(order.order_id, False, [], 0, rem, [], reason)

        trades: List[Trade] = []
        stp_cancelled: List[str] = []

        while order.remaining > 0:
            self._prune_side(opp_side)
            if not opp_heap:
                break
            best_px = -opp_heap[0] if opp_side == Side.BUY else opp_heap[0]
            if not self._price_crosses(order, best_px):
                break
            queue = opp_book[best_px]
            resting = queue[0]
            if not resting.active or resting.remaining == 0:
                queue.popleft()
                continue

            if order.stp != STPMode.NONE and resting.trader_id == order.trader_id:
                if order.stp == STPMode.CANCEL_INCOMING:
                    cancelled = order.remaining
                    order.remaining = 0
                    order.active = False
                    return OrderResult(order.order_id, True, trades, 0, cancelled, stp_cancelled, "stp_cancel_incoming")
                # CANCEL_RESTING
                resting.active = False
                resting.remaining = 0
                queue.popleft()
                stp_cancelled.append(resting.order_id)
                continue

            qty = min(order.remaining, resting.remaining)
            order.remaining -= qty
            resting.remaining -= qty

            buy_id = order.order_id if order.side == Side.BUY else resting.order_id
            sell_id = resting.order_id if order.side == Side.BUY else order.order_id
            trade = Trade(
                trade_id=self._next_trade_id(),
                buy_order_id=buy_id,
                sell_order_id=sell_id,
                price=best_px,
                qty=qty,
                maker_order_id=resting.order_id,
                taker_order_id=order.order_id,
            )
            trades.append(trade)
            self.trades.append(trade)

            if resting.remaining == 0:
                resting.active = False
                queue.popleft()

        cancelled_qty = 0
        if order.remaining > 0:
            if order.order_type == OrderType.LIMIT:
                self._add_resting(order)
            else:
                cancelled_qty = order.remaining
                order.remaining = 0
                order.active = False
        else:
            order.active = False
            self._orders[order.order_id] = order

        return OrderResult(order.order_id, True, trades, order.remaining, cancelled_qty, stp_cancelled)

    def cancel(self, order_id: str) -> bool:
        order = self._orders.get(order_id)
        if not order or not order.active or order.remaining <= 0:
            return False
        order.active = False
        order.remaining = 0
        return True

    def amend_qty(self, order_id: str, new_qty: int) -> bool:
        """Reduce preserves FIFO time priority; increase moves to back of queue."""
        if new_qty <= 0:
            return self.cancel(order_id)
        order = self._orders.get(order_id)
        if not order or not order.active or order.remaining <= 0:
            return False
        if new_qty == order.remaining:
            return True
        if new_qty < order.remaining:
            order.remaining = new_qty
            return True
        # Increasing remaining quantity loses time priority
        order.active = False
        old_remaining = order.remaining
        order.remaining = 0
        replacement = Order(
            order_id=order.order_id,
            trader_id=order.trader_id,
            side=order.side,
            order_type=OrderType.LIMIT,
            qty=new_qty,
            price=order.price,
            stp=order.stp,
        )
        # Re-insert directly at back of queue (same price level)
        self._orders[order.order_id] = replacement
        self._add_resting(replacement)
        del old_remaining
        return True
