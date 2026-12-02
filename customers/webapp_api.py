import hashlib
import hmac
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qsl

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from customers.models import Customer

WEBAPP_FILE = Path(settings.BASE_DIR) / "webapp" / "index.html"
INIT_DATA_MAX_AGE = 24 * 60 * 60
LANGUAGES = {"uz", "ru"}


def telegram_user(request):
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    token = settings.BOT_TOKEN
    if not init_data or not token:
        return None

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", "")
    if not received_hash:
        return None

    check_string = "\n".join(f"{key}={pairs[key]}" for key in sorted(pairs))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        return None

    try:
        auth_date = int(pairs.get("auth_date", "0"))
        user = json.loads(pairs.get("user", ""))
    except (ValueError, TypeError):
        return None

    if time.time() - auth_date > INIT_DATA_MAX_AGE or not user.get("id"):
        return None
    return user


def unauthorized():
    return JsonResponse({"error": "unauthorized"}, status=401)


@require_GET
def webapp_index(request):
    if not WEBAPP_FILE.exists():
        raise Http404
    return FileResponse(open(WEBAPP_FILE, "rb"), content_type="text/html; charset=utf-8")


@require_GET
def me(request):
    user = telegram_user(request)
    if user is None:
        return unauthorized()

    customer = Customer.objects.filter(telegram_id=user["id"]).first()
    if customer is None:
        return JsonResponse({"registered": False})

    return JsonResponse({
        "registered": True,
        "language": customer.language,
        "phone": customer.phone_number,
        "full_name": customer.full_name,
    })


@csrf_exempt
@require_POST
def register(request):
    user = telegram_user(request)
    if user is None:
        return unauthorized()

    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "bad_json"}, status=400)

    language = body.get("language")
    digits = re.sub(r"\D", "", str(body.get("phone", "")))

    if language not in LANGUAGES:
        return JsonResponse({"error": "bad_language"}, status=400)
    if not 9 <= len(digits) <= 15:
        return JsonResponse({"error": "bad_phone"}, status=400)

    full_name = " ".join(
        part for part in (user.get("first_name"), user.get("last_name")) if part
    ) or user.get("username") or str(user["id"])

    customer, created = Customer.objects.update_or_create(
        telegram_id=user["id"],
        defaults={
            "full_name": full_name,
            "phone_number": "+" + digits,
            "language": language,
        },
    )

    return JsonResponse({
        "registered": True,
        "created": created,
        "language": customer.language,
        "phone": customer.phone_number,
    })
