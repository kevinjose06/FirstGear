def split_inclusive_gst(amount: int, gst_pct: int = 18) -> tuple[int, int, int]:
    """Split an inclusive rupee amount into (taxable_value, cgst, sgst)."""
    if amount <= 0:
        return 0, 0, 0
    taxable = round(amount * 100 / (100 + gst_pct))
    gst = amount - taxable
    cgst = gst // 2
    sgst = gst - cgst
    return taxable, cgst, sgst

def format_invoice_number(seq: int, year: int = 2026) -> str:
    return f"FG-{year}-{seq:04d}"

def compute_payout(hours: int, rate: int) -> int:
    return max(0, hours) * max(0, rate)
