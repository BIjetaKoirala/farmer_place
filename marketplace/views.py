from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Avg, Count, Max, Min
from django.db.models.functions import Lower
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from accounts.models import Profile
from orders.models import Order, OrderItem

from accounts.notifications import notify

from .models import Produce, ReferencePrice, Review
from .forms import ProduceForm, ReviewForm



def home(request):
    base = Produce.objects.filter(is_available=True, farmer__profile__is_verified=True)
    items = base.select_related("farmer__profile")

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    location = request.GET.get("location", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    show_all = bool(request.GET.get("all"))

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

    counts = {
        row["category"]: row["n"]
        for row in base.order_by().values("category").annotate(n=Count("id"))
    }
    category_tiles = []
    for value, label in Produce.CATEGORY_CHOICES:
        sample = base.filter(category=value).exclude(image="").first()
        category_tiles.append(
            {
                "value": value,
                "label": label,
                "count": counts.get(value, 0),
                "image": sample.image.url if sample else "",
            }
        )

    filtering = bool(q or category or location or max_price or show_all)

    farmer_cards = []
    if not filtering:
        farmers = (
            User.objects.filter(profile__role="farmer", profile__is_verified=True)
            .select_related("profile")
            .annotate(n=Count("produce"))
            .order_by("-n", "-date_joined")[:4]
        )
        
        for u in farmers:
            sample = base.filter(farmer=u).exclude(image="").first()
            photo = u.profile.farm_photo.url if u.profile.farm_photo else ""
            logo = u.profile.farm_logo.url if u.profile.farm_logo else ""
            farmer_cards.append(
                {
                    "user": u,
                    "profile": u.profile,
                    "n": u.n,
                    "image": photo or (sample.image.url if sample else ""),
                    "logo": logo,
                }
            )
                    
    context = {
        "items": items,
        "products": items if filtering else items[:4],
        "categories": Produce.CATEGORY_CHOICES,
        "category_tiles": category_tiles,
        "farmer_cards": farmer_cards,
        "q": q,
        "category": category,
        "location": location,
        "max_price": max_price,
        "show_all": show_all,
        "filtering": filtering,
        "farm_count": Profile.objects.filter(role="farmer", is_verified=True).count(),
        "produce_count": base.count(),
        "buyer_count": Profile.objects.filter(role="buyer").count(),
        "delivered_count": Order.objects.filter(status="delivered").count(),
        "hero_image": base.exclude(image="").first(),
    }
    return render(request, "marketplace/home.html", context)

def farm_detail(request, user_id):
    farmer = get_object_or_404(User, pk=user_id, profile__role="farmer")
    items = farmer.produce.filter(is_available=True)
    reviews = farmer.reviews_received.select_related("buyer")
    avg_rating = reviews.aggregate(avg=Avg("rating"))["avg"]

    can_review = False
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        if profile and profile.role == "buyer":
            can_review = OrderItem.objects.filter(
                farmer=farmer, order__buyer=request.user
            ).exists()

    context = {
        "farmer": farmer,
        "items": items,
        "reviews": reviews,
        "avg_rating": avg_rating,
        "can_review": can_review,
    }
    return render(request, "marketplace/farm_detail.html", context)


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
    return render(
        request, "marketplace/produce_form.html", {"form": form, "title": "List new produce"}
    )


@login_required
def produce_edit(request, pk):
    item = get_object_or_404(Produce, pk=pk, farmer=request.user)
    form = ProduceForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Produce updated.")
        return redirect("produce_detail", pk=item.pk)
    return render(
        request, "marketplace/produce_form.html", {"form": form, "title": f"Edit {item.name}"}
    )


@login_required
def produce_delete(request, pk):
    item = get_object_or_404(Produce, pk=pk, farmer=request.user)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Produce deleted.")
        return redirect("farmer_dashboard")
    return render(request, "marketplace/produce_confirm_delete.html", {"item": item})


@login_required
def review_create(request, user_id):
    farmer = get_object_or_404(User, pk=user_id, profile__role="farmer")
    profile = getattr(request.user, "profile", None)
    if profile is None or profile.role != "buyer":
        messages.error(request, "Only buyers can leave reviews.")
        return redirect("farm_detail", user_id=farmer.pk)

    has_bought = OrderItem.objects.filter(farmer=farmer, order__buyer=request.user).exists()
    if not has_bought:
        messages.error(request, "You can only review farms you have ordered from.")
        return redirect("farm_detail", user_id=farmer.pk)

    existing = Review.objects.filter(farmer=farmer, buyer=request.user).first()
    form = ReviewForm(request.POST or None, instance=existing)
    if request.method == "POST" and form.is_valid():
        review = form.save(commit=False)
        review.farmer = farmer
        review.buyer = request.user
        review.save()
        notify(
            farmer,
            f"{request.user.username} left you a {review.rating}/5 review.",
            reverse("farm_detail", args=[farmer.pk]),
        )
        messages.success(request, "Thank you for your review.")
        return redirect("farm_detail", user_id=farmer.pk)
    return render(request, "marketplace/review_form.html", {"form": form, "farmer": farmer})


def price_tip(request):
    name = request.GET.get("name", "").strip()
    unit = request.GET.get("unit", "").strip()
    if len(name) < 2:
        return JsonResponse({"found": False})
    qs = Produce.objects.filter(
        name__icontains=name, is_available=True, farmer__profile__is_verified=True
    )
    if unit:
        qs = qs.filter(unit__iexact=unit)
    stats = qs.aggregate(avg=Avg("price"), low=Min("price"), high=Max("price"), count=Count("id"))
    if not stats["count"]:
        return JsonResponse({"found": False})
    return JsonResponse(
        {
            "found": True,
            "avg": round(float(stats["avg"]), 2),
            "low": float(stats["low"]),
            "high": float(stats["high"]),
            "count": stats["count"],
            "unit": unit,
        }
    )


def market_prices(request):
    rows = list(
        Produce.objects.filter(is_available=True, farmer__profile__is_verified=True)
        .annotate(item=Lower("name"))
        .values("item", "unit")
        .annotate(avg=Avg("price"), low=Min("price"), high=Max("price"), listings=Count("id"))
        .order_by("item")
    )
    refs = {
        (r.name.strip().lower(), r.unit.strip().lower()): r
        for r in ReferencePrice.objects.all()
    }
    cheaper = compared = 0
    for row in rows:
        ref = refs.get((row["item"], row["unit"].strip().lower()))
        row["ref"] = ref
        if ref and ref.price:
            ours, theirs = float(row["avg"]), float(ref.price)
            row["diff"] = round(abs(theirs - ours), 2)
            row["pct"] = round(abs(theirs - ours) / theirs * 100)
            row["is_lower"] = ours < theirs
            row["is_higher"] = ours > theirs
            compared += 1
            if ours < theirs:
                cheaper += 1
    return render(
        request,
        "marketplace/market_prices.html",
        {"rows": rows, "compared": compared, "cheaper": cheaper},
    )