from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from accounts.models import Profile
from marketplace.models import Produce

FARMERS = [
    {
        "username": "demo_farmer1",
        "farm": "Green Valley Farm",
        "location": "Birgunj",
        "practices": "Organic farming with compost. No synthetic pesticides.",
        "produce": [
            ("Spinach", "vegetable", 70, "kg", 30, "Organic"),
            ("Cauliflower", "vegetable", 90, "kg", 40, "Organic"),
            ("Rice", "grain", 85, "kg", 200, "Traditional"),
        ],
    },
    {
        "username": "demo_farmer2",
        "farm": "Himalayan Orchard",
        "location": "Pokhara",
        "practices": "Traditional hill farming, rain-fed, hand picked.",
        "produce": [
            ("Orange", "fruit", 140, "kg", 60, "Rain-fed"),
            ("Banana", "fruit", 120, "kg", 50, "Natural"),
            ("Milk", "dairy", 100, "litre", 25, "Grass-fed cows"),
        ],
    },
]


class Command(BaseCommand):
    help = "Create demo farmers, produce and a buyer for testing (password: demo12345)."

    def handle(self, *args, **options):
        for data in FARMERS:
            user, created = User.objects.get_or_create(username=data["username"])
            if created:
                user.set_password("demo12345")
                user.save()
            Profile.objects.update_or_create(
                user=user,
                defaults={
                    "role": "farmer",
                    "phone": "9800000000",
                    "farm_name": data["farm"],
                    "farm_location": data["location"],
                    "farming_practices": data["practices"],
                    "is_verified": True,
                },
            )
            for name, category, price, unit, qty, method in data["produce"]:
                Produce.objects.get_or_create(
                    farmer=user,
                    name=name,
                    defaults={
                        "category": category,
                        "price": price,
                        "unit": unit,
                        "quantity": qty,
                        "growing_method": method,
                        "description": f"Fresh {name.lower()} from {data['farm']}.",
                    },
                )

        buyer, created = User.objects.get_or_create(username="demo_buyer")
        if created:
            buyer.set_password("demo12345")
            buyer.save()
        Profile.objects.update_or_create(
            user=buyer, defaults={"role": "buyer", "phone": "9811111111"}
        )

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready. Log in as demo_farmer1, demo_farmer2 or demo_buyer (password: demo12345)."
        ))