import json
from urllib import request
from urllib.request import Request, urlopen
from django.conf import settings

def send_order_to_driver(order) -> None:
    if order.driver_id is None:
        raise ValueError("Buyurtmaga haydovchi biriktirilmagan")

    if not settings.BOT_TOKEN:
        raise ValueError("BOT_TOKEN sozlanmagan")

    pickup = order.pickup_address
    if not  pickup:
        pickup = f"{order.pickup_latitude}, {order.pickup_longitude}"

    text = (
        f"🚕 Buyurtma #{order.id}\n\n"
        f"Mijoz: {order.customer.full_name}\n"
        f"Telefon: {order.customer.phone_number}\n\n"
        f"Qayerdan: {pickup}\n"
        f"Qayerga: {order.destination_address}\n"
        f"Izoh: {order.details or '—'}\n"
        f"Tarif: {order.tariff.name}\n"
        f"Boshlang‘ich narx: {order.starting_price:,.0f} so‘m\n"
        f"Har kilometr: {order.price_per_km:,.0f} so‘m"
    )

    if order.distance_km is not None:
        text += f"\n📏 Masofa: {order.distance_km} km"

    if order.total_price is not None:
        text += f"\n💰 Jami: {order.total_price:,.0f} so‘m"
    else:
        text += "\nJami narx hali hisoblanmagan."

    payload = {
        "chat_id": order.driver.telegram_id,
        "text": text,
        "reply_markup": {
            "inline_keyboard": [
                [
                    {
                        "text": "✅ Qabul qilish",
                        "callback_data": f"driver:accept:{order.id}",
                    },
                    {
                        "text": "❌ Rad etish",
                        "callback_data": f"driver:reject:{order.id}",
                    },
                ],
            ],
        },
    }

    request = Request(
        url=f"https://api.telegram.org/bot{settings.BOT_TOKEN}/sendMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urlopen(request,timeout=15)as response:
        result = json.load(response)

    if not result.get("ok"):
        raise ValueError("Telegram xabarni qabul qilmadi")