from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProduceForm
from .models import Produce


def home(request):
    items = Produce.objects.filter(
        is_available=True, farmer__profile__is_verified=True
    ).select_related("farmer__profile")

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    location = request.GET.get("location", "").strip()
    max_price = request.GET.get("max_price", "").strip()

    if q:
        items = items.filter(name__icontains=q)
    if category:
        items = items.filter(category=category)
    if location:
        items = items.filter(farmer__profile__farm_location__icontains=location)
    if max_price:
        try:
            items = items.filter(price__lte=max_price)
        except (ValueError, ArithmeticError):
            pass

    context = {
        "items": items,
        "categories": Produce.CATEGORY_CHOICES,
        "q": q,
        "category": category,
        "location": location,
        "max_price": max_price,
    }
    return render(request, "marketplace/home.html", context)


def farm_detail(request, user_id):
    farmer = get_object_or_404(User, pk=user_id, profile__role="farmer")
    items = farmer.produce.filter(is_available=True)
    return render(
        request, "marketplace/farm_detail.html", {"farmer": farmer, "items": items}
    )


def produce_detail(request, pk):
    item = get_object_or_404(Produce, pk=pk)
    return render(request, "marketplace/produce_detail.html", {"item": item})


@login_required
def produce_create(request):
    profile = getattr(request.user, "profile", None)
    if profile is None or profile.role != "farmer":
        messages.error(request, "Only farmers can list produce.")
        return redirect("home")
    if not profile.is_verified:
        messages.error(request, "Your farm must be verified before you can list produce.")
        return redirect("home")

    form = ProduceForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        produce = form.save(commit=False)
        produce.farmer = request.user
        produce.save()
        messages.success(request, "Produce listed successfully.")
        return redirect("produce_detail", pk=produce.pk)
    return render(request, "marketplace/produce_form.html", {"form": form})