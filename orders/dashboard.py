from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.notifications import notify
from marketplace.models import Produce, Review

from .models import Order, OrderItem

STATUS_OPTIONS = [
    ("confirmed", "Confirmed"),
    ("delivered", "Delivered"),
    ("cancelled", "Cancelled"),
]


def _is_farmer(request):
    profile = getattr(request.user, "profile", None)
    return profile is not None and profile.role == "farmer"


@login_required
def farmer_dashboard(request):
    if not _is_farmer(request):
        messages.error(request, "The dashboard is for farmers only.")
        return redirect("home")

    revenue = ExpressionWrapper(
        F("price") * F("quantity"),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    sold = OrderItem.objects.filter(farmer=request.user).exclude(order__status="cancelled")
    total_sales = sold.aggregate(t=Sum(revenue))["t"] or Decimal("0")

    orders = (
        Order.objects.filter(items__farmer=request.user)
        .distinct()
        .select_related("buyer")
        .prefetch_related("items")
    )
    rows = []
    for order in orders:
        mine = [i for i in order.items.all() if i.farmer_id == request.user.id]
        rows.append(
            {"order": order, "items": mine, "subtotal": sum(i.subtotal for i in mine)}
        )

    produce = list(
        Produce.objects.filter(farmer=request.user).annotate(
            units_sold=Sum(
                "orderitem__quantity", filter=~Q(orderitem__order__status="cancelled")
            )
        )
    )
    avg_rating = Review.objects.filter(farmer=request.user).aggregate(a=Avg("rating"))["a"]

    # ---- chart data ----
    sales_by_day = (
        sold.annotate(day=TruncDate("order__created_at"))
        .values("day")
        .annotate(total=Sum(revenue))
        .order_by("day")
    )
    status_counts = {label: 0 for _, label in Order.STATUS_CHOICES}
    for row in rows:
        status_counts[row["order"].get_status_display()] += 1

    chart_data = {
        "sales_labels": [r["day"].strftime("%d %b") for r in sales_by_day],
        "sales_values": [float(r["total"]) for r in sales_by_day],
        "product_labels": [p.name for p in produce],
        "product_values": [p.units_sold or 0 for p in produce],
        "status_labels": list(status_counts.keys()),
        "status_values": list(status_counts.values()),
    }

    context = {
        "total_sales": total_sales,
        "order_count": len(rows),
        "rows": rows,
        "produce": produce,
        "avg_rating": avg_rating,
        "status_options": STATUS_OPTIONS,
        "chart_data": chart_data,
    }
    return render(request, "orders/dashboard.html", context)


@login_required
@require_POST
def order_update_status(request, pk):
    if not _is_farmer(request):
        return redirect("home")
    order = get_object_or_404(Order.objects.filter(items__farmer=request.user).distinct(), pk=pk)

    if order.status == "cancelled":
        messages.error(request, "A cancelled order cannot be changed.")
        return redirect("farmer_dashboard")

    status = request.POST.get("status")
    valid = {value for value, _ in STATUS_OPTIONS}
    if status in valid and status != order.status:
        with transaction.atomic():
            if status == "cancelled":
                order.restock()
            order.status = status
            order.save()
        notify(
            order.buyer,
            f"Your order #{order.pk} is now {order.get_status_display()}.",
            reverse("order_detail", args=[order.pk]),
        )
        messages.success(request, f"Order #{order.pk} marked as {order.get_status_display()}.")
    return redirect("farmer_dashboard")