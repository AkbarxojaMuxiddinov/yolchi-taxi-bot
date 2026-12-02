import json
from decimal import Decimal
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from customers.models import Customer
from customers.webapp_api import telegram_user, unauthorized
from orders.models import Order
from orders.pricing import calculate_price, get_route_distance
from tariffs.models import Tariff


def money(value):
    return None if value is None else float(value)


def tariff_data(tariff):
    return {
        "id": tariff.id,
        "name": tariff.name,
        "starting_price": money(tariff.starting_price),
        "price_per_km": money(tariff.price_per_km),
    }


def order_data(order):
    pickup = order.pickup_address
    if not pickup and order.pickup_latitude is not None:
        pickup = f"{order.pickup_latitude:.5f}, {order.pickup_longitude:.5f}"
    return {
        "id": order.id,
        "status": order.status,
        "pickup": pickup,
        "destination": order.destination_address,
        "tariff": order.tariff.name,
        "distance_km": money(order.distance_km),
        "total_price": money(order.total_price),
        "created_at": order.created_at.isoformat(),
    }


def current_customer(request):
    user = telegram_user(request)
    if user is None:
        return None
    return Customer.objects.filter(telegram_id=user["id"]).first()


def read_json(request):
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return None


def number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result


def notify_customer(customer, order):
    if not settings.BOT_TOKEN:
        return
    if customer.language == "ru":
        text = f"✅ Заказ #{order.id} принят.\nСтатус: ожидает назначения водителя."
    else:
        text = f"✅ Buyurtma #{order.id} qabul qilindi.\nHolati: kutilmoqda."
    request = Request(
        url=f"https://api.telegram.org/bot{settings.BOT_TOKEN}/sendMessage",
        data=json.dumps({"chat_id": customer.telegram_id, "text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10):
            pass
    except (URLError, TimeoutError, OSError):
        pass


@require_GET
def tariffs(request):
    if telegram_user(request) is None:
        return unauthorized()
    items = Tariff.objects.filter(is_active=True).order_by("id")
    return JsonResponse({"tariffs": [tariff_data(t) for t in items]})


@require_GET
def orders(request):
    customer = current_customer(request)
    if customer is None:
        return unauthorized()
    items = (
        Order.objects.filter(customer=customer)
        .select_related("tariff")
        .order_by("-created_at", "-id")[:5]
    )
    return JsonResponse({"orders": [order_data(o) for o in items]})


@csrf_exempt
@require_POST
def route(request):
    if telegram_user(request) is None:
        return unauthorized()
    body = read_json(request) or {}
    coords = [number(body.get(k)) for k in ("pickup_latitude", "pickup_longitude", "destination_latitude", "destination_longitude")]
    if any(c is None for c in coords):
        return JsonResponse({"error": "bad_coordinates"}, status=400)
    try:
        distance = get_route_distance(*coords)
    except (OSError, ValueError, KeyError, TypeError):
        return JsonResponse({"error": "route_failed"}, status=502)
    return JsonResponse({"distance_km": money(distance)})


@csrf_exempt
@require_POST
def create_order(request):
    customer = current_customer(request)
    if customer is None:
        return unauthorized()
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "bad_json"}, status=400)

    tariff = Tariff.objects.filter(id=body.get("tariff_id"), is_active=True).first()
    if tariff is None:
        return JsonResponse({"error": "bad_tariff"}, status=400)

    pickup_lat = number(body.get("pickup_latitude"))
    pickup_lng = number(body.get("pickup_longitude"))
    dest_lat = number(body.get("destination_latitude"))
    dest_lng = number(body.get("destination_longitude"))
    pickup_address = str(body.get("pickup_address") or "").strip()[:500]
    destination_address = str(body.get("destination_address") or "").strip()[:500]
    details = str(body.get("details") or "").strip()[:2000]

    has_pickup = pickup_address or (pickup_lat is not None and pickup_lng is not None)
    if dest_lat is not None and dest_lng is not None and not destination_address:
        destination_address = f"📍 {dest_lat:.5f}, {dest_lng:.5f}"
    if not has_pickup or not destination_address:
        return JsonResponse({"error": "bad_address"}, status=400)

    distance = None
    total = None
    if None not in (pickup_lat, pickup_lng, dest_lat, dest_lng):
        try:
            distance = get_route_distance(pickup_lat, pickup_lng, dest_lat, dest_lng)
        except (OSError, ValueError, KeyError, TypeError):
            distance = None
    if distance is not None:
        total = calculate_price(tariff.starting_price, tariff.price_per_km, Decimal(distance))

    order = Order.objects.create(
        customer=customer,
        tariff=tariff,
        pickup_address=pickup_address if pickup_lat is None else "",
        pickup_latitude=pickup_lat,
        pickup_longitude=pickup_lng,
        destination_address=destination_address,
        destination_latitude=dest_lat,
        destination_longitude=dest_lng,
        details=details,
        starting_price=tariff.starting_price,
        price_per_km=tariff.price_per_km,
        distance_km=distance,
        total_price=total,
    )
    notify_customer(customer, order)
    order.tariff = tariff
    return JsonResponse({"order": order_data(order)})


@csrf_exempt
@require_POST
def cancel_order(request, order_id):
    customer = current_customer(request)
    if customer is None:
        return unauthorized()
    updated = Order.objects.filter(
        id=order_id,
        customer=customer,
        status=Order.Status.WAITING,
    ).update(status=Order.Status.CANCELLED)
    if not updated:
        return JsonResponse({"error": "not_cancellable"}, status=409)
    return JsonResponse({"cancelled": True})
