from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from marketplace.models import Produce

from .cart import Cart
from .forms import CheckoutForm
from .models import Order, OrderItem


def _get_quantity(request):
    try:
        return int(request.POST.get("quantity", 1))
    except ValueError:
        return 1


def cart_detail(request):
    return render(request, "orders/cart.html", {"cart": Cart(request)})


@require_POST
def cart_add(request, pk):
    produce = get_object_or_404(Produce, pk=pk, is_available=True)
    cart = Cart(request)
    wanted = cart.cart.get(str(pk), 0) + max(_get_quantity(request), 1)
    if wanted > produce.quantity:
        messages.error(request, f"Only {produce.quantity} {produce.unit} available.")
    else:
        cart.update(pk, wanted)
        messages.success(request, f"{produce.name} added to your cart.")
    return redirect("orders:cart")


@require_POST
def cart_update(request, pk):
    produce = get_object_or_404(Produce, pk=pk)
    quantity = _get_quantity(request)
    if quantity > produce.quantity:
        messages.error(request, f"Only {produce.quantity} {produce.unit} available.")
    else:
        Cart(request).update(pk, quantity)
    return redirect("orders:cart")


@require_POST
def cart_remove(request, pk):
    Cart(request).remove(pk)
    return redirect("orders:cart")


@login_required
def checkout(request):
    cart = Cart(request)
    if not cart.cart:
        messages.error(request, "Your cart is empty.")
        return redirect("orders:cart")

    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            products = {
                str(p.pk): p
                for p in Produce.objects.select_for_update().filter(pk__in=cart.cart.keys())
            }

            # Check every item before saving anything
            for key, qty in list(cart.cart.items()):
                produce = products.get(key)
                if not produce or not produce.is_available:
                    cart.remove(key)
                    messages.error(request, "An unavailable item was removed from your cart.")
                    return redirect("orders:cart")
                if qty > produce.quantity:
                    messages.error(request, f"Only {produce.quantity} {produce.unit} of {produce.name} left.")
                    return redirect("orders:cart")

            order = form.save(commit=False)
            order.buyer = request.user
            order.total = sum(products[k].price * q for k, q in cart.cart.items())
            order.save()

            for key, qty in cart.cart.items():
                produce = products[key]
                OrderItem.objects.create(
                    order=order,
                    produce=produce,
                    farmer=produce.farmer,
                    name=produce.name,
                    price=produce.price,
                    quantity=qty,
                    unit=produce.unit,
                )
                produce.quantity -= qty
                if produce.quantity == 0:
                    produce.is_available = False
                produce.save()

        cart.clear()
        messages.success(request, "Order placed!")
        return redirect("orders:detail", pk=order.pk)

    return render(request, "orders/checkout.html", {"form": form, "cart": cart})


@login_required
def order_list(request):
    orders = Order.objects.filter(buyer=request.user)
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, buyer=request.user)
    return render(request, "orders/order_detail.html", {"order": order})