from django.contrib import messages
from .emails import send_order_placed
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.notifications import notify
from marketplace.models import Produce

from .cart import cart_items, clear_cart, get_cart, save_cart
from .forms import CheckoutForm
from .models import Order, OrderItem
from .promo import apply_promo
from .emails import send_order_placed



def _farmers_cannot_shop(request):
    profile = getattr(request.user, "profile", None)
    if request.user.is_authenticated and profile is not None and profile.role == "farmer":
        messages.error(request, "Farmers sell produce, so they do not have a cart.")
        return True
    return False

@require_POST
def cart_add(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    produce = get_object_or_404(
        Produce, pk=pk, is_available=True, farmer__profile__is_verified=True
    )
    if produce.quantity < 1:
        messages.error(request, "Sorry, this item is out of stock.")
        return redirect("produce_detail", pk=pk)
    try:
        qty = max(int(request.POST.get("quantity", 1)), 1)
    except ValueError:
        qty = 1
    cart = get_cart(request)
    new_qty = cart.get(str(pk), 0) + qty
    if new_qty > produce.quantity:
        new_qty = produce.quantity
        messages.warning(request, f"Only {produce.quantity} {produce.unit} available.")
    cart[str(pk)] = new_qty
    save_cart(request, cart)
    messages.success(request, f"{produce.name} added to your cart.")
    return redirect("cart")


def cart_detail(request):
    if _farmers_cannot_shop(request):
        return redirect("home")
    items, total = cart_items(request)
    items, total, discount = apply_promo(items)
    return render(request, "orders/cart.html", {"items": items, "total": total, "discount": discount})

@require_POST
def cart_update(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    produce = get_object_or_404(Produce, pk=pk)
    try:
        qty = int(request.POST.get("quantity", 1))
    except ValueError:
        qty = 1

    cart = get_cart(request)
    if qty <= 0:
        cart.pop(str(pk), None)
    else:
        if qty > produce.quantity:
            qty = produce.quantity
            messages.warning(request, f"Only {produce.quantity} {produce.unit} available.")
        cart[str(pk)] = qty
    save_cart(request, cart)
    return redirect("cart")


@require_POST
def cart_remove(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    cart = get_cart(request)
    cart.pop(str(pk), None)
    save_cart(request, cart)
    return redirect("cart")


@login_required
def checkout(request):
    if _farmers_cannot_shop(request):
        return redirect("home")
    profile = getattr(request.user, "profile", None)
    if profile is None or profile.role != "buyer":
        messages.error(request, "Only buyer accounts can place orders.")
        return redirect("home")

    items, total = cart_items(request)
    if not items:
        messages.error(request, "Your cart is empty.")
        return redirect("cart")
    items, total, discount = apply_promo(items)

    form = CheckoutForm(request.POST or None, initial={"phone": profile.phone})
    if request.method == "POST" and form.is_valid():
        farmers = {}
        with transaction.atomic():
            order = form.save(commit=False)
            order.buyer = request.user
            order.total = total
            order.save()
            for row in items:
                p = row["produce"]
                OrderItem.objects.create(
                    order=order,
                    produce=p,
                    farmer=p.farmer,
                    name=p.name,
                    price=p.price,
                    quantity=row["quantity"],
                    free_quantity=row["free_qty"],
                    unit=p.unit,
                )
                farmers[p.farmer_id] = p.farmer
                p.quantity -= row["quantity"]
                if p.quantity <= 0:
                    p.quantity = 0
                    p.is_available = False
                p.save()
        clear_cart(request)
        clear_cart(request)
        send_order_placed(order)
        
        notify(
            request.user,
            f"Your order #{order.pk} was placed (Rs. {order.total}). The farmer will confirm it soon.",
            reverse("order_detail", args=[order.pk]),
        )
        for farmer in farmers.values():
            notify(
                farmer,
                f"New order #{order.pk} from {order.full_name}.",
                reverse("farmer_dashboard"),
            )
        messages.success(request, f"Order #{order.pk} placed successfully.")
        return redirect("order_detail", pk=order.pk)
    return render(request, "orders/checkout.html", {"form": form, "items": items, "total": total, "discount": discount})
@login_required
def order_list(request):
    if _farmers_cannot_shop(request):
        return redirect("home")
    orders = Order.objects.filter(buyer=request.user)
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    order = get_object_or_404(Order, pk=pk, buyer=request.user)
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
def order_invoice(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    order = get_object_or_404(Order, pk=pk, buyer=request.user)
    return render(request, "orders/invoice.html", {"order": order})


@login_required
@require_POST
def order_cancel(request, pk):
    if _farmers_cannot_shop(request):
        return redirect("home")
    order = get_object_or_404(Order, pk=pk, buyer=request.user)
    if order.status != "pending":
        messages.error(request, "Only pending orders can be cancelled.")
        return redirect("order_detail", pk=order.pk)

    with transaction.atomic():
        order.restock()
        order.status = "cancelled"
        order.save()

    farmers = {item.farmer for item in order.items.select_related("farmer") if item.farmer}
    for farmer in farmers:
        notify(
            farmer,
            f"Order #{order.pk} was cancelled by the buyer.",
            reverse("farmer_dashboard"),
        )
    messages.success(request, f"Order #{order.pk} cancelled.")
    return redirect("order_detail", pk=order.pk)