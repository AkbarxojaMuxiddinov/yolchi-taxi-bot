import hashlib
import hmac
import json
from unittest.mock import patch
from urllib.parse import urlencode

from django.test import RequestFactory, SimpleTestCase, override_settings

from .webapp_api import telegram_user


@override_settings(BOT_TOKEN="test-token")
class TelegramSignatureTests(SimpleTestCase):
    def setUp(self):
        self.user = json.dumps({"id": 123, "first_name": "Ali"})
        self.data = {"auth_date": "1000", "user": self.user}
        check_string = "\n".join(f"{key}={self.data[key]}" for key in sorted(self.data))
        secret = hmac.new(b"WebAppData", b"test-token", hashlib.sha256).digest()
        self.data["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()

    @patch("customers.webapp_api.time.time", return_value=1100)
    def test_valid_signature_returns_telegram_user(self, _time):
        request = RequestFactory().get("/", HTTP_X_TELEGRAM_INIT_DATA=urlencode(self.data))
        self.assertEqual(telegram_user(request)["id"], 123)

    @patch("customers.webapp_api.time.time", return_value=1100)
    def test_changed_user_is_rejected(self, _time):
        self.data["user"] = json.dumps({"id": 999})
        request = RequestFactory().get("/", HTTP_X_TELEGRAM_INIT_DATA=urlencode(self.data))
        self.assertIsNone(telegram_user(request))
