from decimal import Decimal

from marketplace.models import Produce

SESSION_KEY = "cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.get(SESSION_KEY, {})

    def save(self):
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True

    def add(self, produce_id, quantity=1):
        key = str(produce_id)
        self.cart[key] = self.cart.get(key, 0) + quantity
        self.save()

    def update(self, produce_id, quantity):
        if quantity <= 0:
            self.remove(produce_id)
            return
        self.cart[str(produce_id)] = quantity
        self.save()

    def remove(self, produce_id):
        if self.cart.pop(str(produce_id), None) is not None:
            self.save()

    def clear(self):
        self.cart = {}
        self.save()

    def __iter__(self):
        for produce in Produce.objects.filter(pk__in=self.cart.keys()):
            quantity = self.cart[str(produce.pk)]
            yield {
                "produce": produce,
                "quantity": quantity,
                "subtotal": produce.price * quantity,
            }

    def __len__(self):
        return sum(self.cart.values())

    @property
    def total(self):
        return sum((item["subtotal"] for item in self), Decimal("0"))
    

def get_cart(request):
    return request.session.get(SESSION_KEY, {})


def save_cart(request, cart):
    request.session[SESSION_KEY] = cart
    request.session.modified = True


def clear_cart(request):
    request.session.pop(SESSION_KEY, None)
    request.session.modified = True


def cart_items(request):
    cart = Cart(request)
    return list(cart), cart.total
