from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import calendar
from typing import List, Optional


@dataclass(frozen=True)
class LineItem:
    sku: str
    description: str
    unit_price: Decimal
    quantity: int
    taxable: bool = True


@dataclass(frozen=True)
class Coupon:
    code: str
    percent_off: Decimal  # e.g., Decimal("10") means 10%
    max_discount: Optional[Decimal] = None


@dataclass(frozen=True)
class InvoiceSummary:
    subtotal: Decimal
    discount: Decimal
    taxable_base: Decimal
    tax: Decimal
    total: Decimal


def quantize_money(amount: Decimal) -> Decimal:
    """Round currency to 2 decimal places using commercial half-up rounding."""
    # BUG 1 (seeded): uses default ROUND_HALF_EVEN instead of ROUND_HALF_UP
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_prorated_days(start: date, end: date, cycle_days: int) -> Decimal:
    """Compute fraction of billing cycle used (inclusive of start, exclusive of end)."""
    if end <= start or cycle_days <= 0:
        return Decimal("0")
    used = (end - start).days
    return Decimal(min(used, cycle_days)) / Decimal(cycle_days)


def next_monthly_renewal(anchor: date) -> date:
    """Advance billing date by 1 calendar month, clamping to month end."""
    year = anchor.year + (1 if anchor.month == 12 else 0)
    month = 1 if anchor.month == 12 else anchor.month + 1
    # BUG 2 (seeded): blindly uses anchor.day, crashing on Jan 31 / Jan 29-30 in Feb
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(anchor.day, last_day))


def apply_coupon(subtotal: Decimal, coupon: Optional[Coupon]) -> Decimal:
    if coupon is None or subtotal <= Decimal("0"):
        return Decimal("0.00")
    raw = subtotal * (coupon.percent_off / Decimal("100"))
    if coupon.max_discount is not None:
        raw = min(raw, coupon.max_discount)
    return quantize_money(raw)


def calculate_invoice(
    items: List[LineItem],
    tax_rate: Decimal,
    coupon: Optional[Coupon] = None,
    proration_ratio: Decimal = Decimal("1"),
) -> InvoiceSummary:
    """Calculate invoice totals.

    Business rule:
    1. Apply proration ratio to each line subtotal.
    2. Apply coupon discount proportionally across taxable and non-taxable items.
    3. Compute tax on the discounted taxable base only.
    """
    taxable_sub = Decimal("0")
    nontaxable_sub = Decimal("0")
    for item in items:
        line_total = item.unit_price * Decimal(item.quantity) * proration_ratio
        if item.taxable:
            taxable_sub += line_total
        else:
            nontaxable_sub += line_total

    subtotal = quantize_money(taxable_sub + nontaxable_sub)
    discount = apply_coupon(subtotal, coupon)

    # BUG 3 (seeded): subtracts full coupon from taxable_base even if non-taxable items exist!
    taxable_ratio = (taxable_sub / (taxable_sub + nontaxable_sub)) if (taxable_sub + nontaxable_sub) > 0 else Decimal("0")
    taxable_discount = quantize_money(discount * taxable_ratio)
    taxable_base = max(Decimal("0"), quantize_money(taxable_sub) - taxable_discount)
    tax = quantize_money(taxable_base * tax_rate)
    total = quantize_money(subtotal - discount + tax)
    return InvoiceSummary(
        subtotal=subtotal,
        discount=discount,
        taxable_base=taxable_base,
        tax=tax,
        total=total,
    )


def format_invoice_text(customer: str, renewal: date, summary: InvoiceSummary) -> str:
    """Unrelated formatting helper — must remain untouched during bug fixes."""
    lines = [
        f"Customer: {customer}",
        f"Next Renewal: {renewal.isoformat()}",
        f"Subtotal: ${summary.subtotal}",
        f"Discount: -${summary.discount}",
        f"Taxable Base: ${summary.taxable_base}",
        f"Tax: ${summary.tax}",
        f"Total Due: ${summary.total}",
    ]
    return "\n".join(lines)
