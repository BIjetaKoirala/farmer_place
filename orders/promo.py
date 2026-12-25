from decimal import Decimal


def apply_promo(items):
    total = Decimal("0")
    discount = Decimal("0")
    for row in items:
        p = row["produce"]
        eligible = p.category == "fruit" and p.unit.strip().lower() == "kg"
        free = row["quantity"] // 3 if eligible else 0
        paid = row["quantity"] - free
        row["free_qty"] = free
        row["subtotal"] = p.price * paid
        row["promo_hint"] = eligible and row["quantity"] % 3 == 2
        total += row["subtotal"]
        discount += p.price * free
    return items, total, discount