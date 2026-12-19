from datetime import date
from decimal import Decimal
from billing import (
    Coupon,
    LineItem,
    calculate_invoice,
    format_invoice_text,
    next_monthly_renewal,
    quantize_money,
)


def test_commercial_half_up_rounding():
    assert quantize_money(Decimal("1.005")) == Decimal("1.01")
    assert quantize_money(Decimal("2.345")) == Decimal("2.35")
    assert quantize_money(Decimal("0.025")) == Decimal("0.03")


def test_next_monthly_renewal_month_end_and_leap_year():
    assert next_monthly_renewal(date(2024, 1, 31)) == date(2024, 2, 29)
    assert next_monthly_renewal(date(2025, 1, 31)) == date(2025, 2, 28)
    assert next_monthly_renewal(date(2026, 3, 31)) == date(2026, 4, 30)
    assert next_monthly_renewal(date(2026, 12, 15)) == date(2027, 1, 15)


def test_coupon_allocated_proportionally_across_taxable_items():
    items = [
        LineItem("SVC", "Cloud Compute", Decimal("100.00"), 1, taxable=True),
        LineItem("GIFT", "Prepaid Credit", Decimal("100.00"), 1, taxable=False),
    ]
    coupon = Coupon("SAVE20", percent_off=Decimal("20"))
    # Total subtotal = 200.00, discount = 40.00 (50% taxable -> 20 off taxable, 20 off non-taxable)
    s = calculate_invoice(items, tax_rate=Decimal("0.10"), coupon=coupon)
    assert s.subtotal == Decimal("200.00")
    assert s.discount == Decimal("40.00")
    assert s.taxable_base == Decimal("80.00")
    assert s.tax == Decimal("8.00")
    assert s.total == Decimal("168.00")


def test_existing_formatter_still_matches():
    s = calculate_invoice([LineItem("X", "Plan", Decimal("50.00"), 1)], Decimal("0.08"))
    txt = format_invoice_text("Acme", date(2026, 6, 1), s)
    assert "Customer: Acme" in txt
    assert "Total Due: $54.00" in txt
