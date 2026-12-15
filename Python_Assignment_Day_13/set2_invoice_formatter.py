import io
import time
from typing import Final, Protocol

# 4: typing.Final constant
TAX_RATE: Final[float] = 0.18


# 3 & 5: InvoiceLine and Invoice with __str__, __repr__, and Printable Protocol
class Printable(Protocol):
    def format_text(self) -> str:
        ...


class InvoiceLine:
    def __init__(self, description: str, qty: int, unit_price: float):
        self.description = description
        self.qty = qty
        self.unit_price = unit_price

    @property
    def total(self) -> float:
        return self.qty * self.unit_price

    def __str__(self) -> str:
        return f"{self.description:<28} {self.qty:>6,d}   ₹{self.unit_price:>10,.2f}   ₹{self.total:>12,.2f}"

    def __repr__(self) -> str:
        return f"InvoiceLine(description={self.description!r}, qty={self.qty!r}, unit_price={self.unit_price!r})"


class Invoice:
    INVOICE_TEMPLATE = """====================================================================
                         TAX INVOICE
====================================================================
Invoice No : {invoice_no}
Customer   : {customer}
--------------------------------------------------------------------
Description                     Qty     Unit Price          Total
--------------------------------------------------------------------
{lines}
--------------------------------------------------------------------
Subtotal   : ₹{subtotal:>14,.2f}
GST (18%)  : ₹{tax:>14,.2f}
Grand Total: ₹{grand_total:>14,.2f}
===================================================================="""

    def __init__(self, invoice_no: str, customer: str, lines: list[InvoiceLine]):
        self.invoice_no = invoice_no
        self.customer = customer
        self.lines = lines

    def format_text(self) -> str:
        subtotal = sum(line.total for line in self.lines)
        tax = subtotal * TAX_RATE
        grand_total = subtotal + tax
        rendered_lines = "\n".join(str(line) for line in self.lines)
        return self.INVOICE_TEMPLATE.format(
            invoice_no=self.invoice_no,
            customer=self.customer,
            lines=rendered_lines,
            subtotal=subtotal,
            tax=tax,
            grand_total=grand_total,
        )

    def __str__(self) -> str:
        return self.format_text()

    def __repr__(self) -> str:
        return f"Invoice(invoice_no={self.invoice_no!r}, customer={self.customer!r}, lines={len(self.lines)} items)"


# Unrelated class satisfying Printable
class PaymentReceipt:
    def __init__(self, receipt_id: str, amount: float):
        self.receipt_id = receipt_id
        self.amount = amount

    def format_text(self) -> str:
        return f"RECEIPT #{self.receipt_id}: Paid ₹{self.amount:,.2f}"


def send_to_printer(doc: Printable) -> None:
    print(doc.format_text())


# 1: Performance Benchmark (+= vs ''.join vs io.StringIO)
def benchmark_string_building(n: int = 1000) -> dict[str, float]:
    items = [InvoiceLine(f"Cloud Node Tier-{i}", (i % 5) + 1, 1250.50) for i in range(n)]

    # Method A: += concatenation
    t0 = time.perf_counter()
    res_concat = ""
    for item in items:
        res_concat += str(item) + "\n"
    t_concat = (time.perf_counter() - t0) * 1000

    # Method B: ''.join()
    t0 = time.perf_counter()
    res_join = "\n".join(str(item) for item in items)
    t_join = (time.perf_counter() - t0) * 1000

    # Method C: io.StringIO
    t0 = time.perf_counter()
    buf = io.StringIO()
    for item in items:
        buf.write(str(item))
        buf.write("\n")
    res_io = buf.getvalue()
    t_io = (time.perf_counter() - t0) * 1000

    return {"+= Concatenation": t_concat, "''.join()": t_join, "io.StringIO": t_io}


if __name__ == "__main__":
    timings = benchmark_string_building(1000)
    print("Benchmark (1,000 lines):", timings)

    sample_lines = [
        InvoiceLine("Dedicated Server Hosting", 2, 14500.00),
        InvoiceLine("Static IP Block (/29)", 1, 3200.50),
        InvoiceLine("Managed Backup Storage", 5, 850.00),
    ]
    inv = Invoice("INV-2026-0042", "Acme Logistics Pvt Ltd", sample_lines)
    receipt = PaymentReceipt("RCPT-991", 43010.09)

    print("\n--- Printable Protocol Output ---")
    send_to_printer(inv)
    print()
    send_to_printer(receipt)