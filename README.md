<div align="center">

# 🚕 Yo'lchi Taksi

**Telegram bot va Telegram Mini App orqali ishlaydigan taksi buyurtma tizimi**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-26A5E4?logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![Telegram Mini App](https://img.shields.io/badge/Telegram-Mini%20App-26A5E4?logo=telegram&logoColor=white)](https://core.telegram.org/bots/webapps)

[@YolchiTaxiUzBot](https://t.me/YolchiTaxiUzBot)

</div>

---

## ✨ Imkoniyatlar

### 👤 Mijoz uchun
- 🌐 **Ikki til** — o'zbek va rus
- 📱 **Ro'yxatdan o'tish** — til tanlash va telefon raqamini Telegram orqali ulashish
- 🗺 **Buyurtma berish** — xaritada yoki manzil yozib, tarif tanlab, narxni oldindan ko'rib
- 📏 **Haqiqiy masofa** — yo'l bo'yicha masofa [OSRM](https://project-osrm.org/) orqali hisoblanadi
- 📋 **Mening buyurtmalarim** — oxirgi 5 ta buyurtma, holati va kutilayotganini bekor qilish
- 💰 **Tariflar** — boshlang'ich narx va har kilometr narxi

### 🚗 Haydovchi uchun
- Buyurtmani botda **qabul qilish** yoki **rad etish**
- Holatni yangilash: **Yo'lga chiqdim → Yetib keldim → Safar tugadi**
- Har bir qadamda mijozga avtomatik xabar boradi

### 🛠 Admin uchun
- Django admin panel: mijozlar, haydovchilar, tariflar va buyurtmalar
- Buyurtmani haydovchiga biriktirib, bir tugma bilan yuborish
- Tanlangan buyurtmalar bo'yicha statistika

---

## 📱 Telegram Mini App

Bot bilan bitta bazada ishlaydigan, Telegram ichida ochiladigan ilova.

- 🧊 **Liquid glass** dizayn, silliq animatsiyalar
- 🌗 **Oq va qora** mavzu
- 🔐 Har bir so'rov **Telegram imzosi** (`initData`) bilan tekshiriladi
- ⚡ Telefonlar uchun yengillashtirilgan rejim

| Ekran | Tavsif |
|---|---|
| Xush kelibsiz | Yangi foydalanuvchi uchun tanishtiruv |
| Ro'yxatdan o'tish | Til → telefon → tayyor |
| Asosiy sahifa | Qidiruv, tariflar, oxirgi safar |
| Buyurtma | Marshrut → tarif → tasdiqlash |
| Safarlarim | Buyurtmalar va ularning holati |

---

## 🏗 Arxitektura

```
            ┌──────────────┐          ┌──────────────────┐
 Telegram ──│  aiogram bot │          │  Mini App (HTML) │── Telegram WebView
            │   main.py    │          │ frontend/        │
            └──────┬───────┘          └────────┬─────────┘
                   │                           │ fetch + initData
                   │                  ┌────────▼─────────┐
                   │                  │  Django API      │
                   │                  │  */webapp_api.py │
                   │                  └────────┬─────────┘
                   └─────────────┬─────────────┘
                          ┌──────▼──────┐
                          │   SQLite    │
                          └─────────────┘
```

## 📂 Loyiha tuzilishi

```
├── main.py                  # Telegram bot (aiogram)
├── manage.py
├── config/                  # Django sozlamalari va URL'lar
├── customers/               # Mijozlar + ro'yxatdan o'tish API
├── drivers/                 # Haydovchilar
├── orders/                  # Buyurtmalar, narx hisobi, buyurtma API
├── tariffs/                 # Tariflar
└── frontend/
    └── index.html           # Telegram Mini App
```

## 🔌 API

Barcha so'rovlar `X-Telegram-Init-Data` sarlavhasini talab qiladi.

| Metod | Yo'l | Vazifasi |
|---|---|---|
| `GET` | `/api/me/` | Foydalanuvchi ro'yxatdan o'tganmi |
| `POST` | `/api/register/` | Til va telefonni saqlash |
| `GET` | `/api/tariffs/` | Faol tariflar |
| `GET` | `/api/orders/` | Oxirgi 5 ta buyurtma |
| `POST` | `/api/route/` | Yo'l bo'yicha masofa |
| `POST` | `/api/orders/create/` | Yangi buyurtma |
| `POST` | `/api/orders/<id>/cancel/` | Buyurtmani bekor qilish |

---

## 🚀 O'rnatish

```bash
git clone https://github.com/AkbarxojaMuxiddinov/yolchi-taxi-bot.git
cd yolchi-taxi-bot

python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # BOT_TOKEN ni kiriting
python manage.py migrate
python manage.py createsuperuser
```

### Ishga tushirish

```bash
python manage.py runserver      # admin panel, API va mini app
python main.py                  # Telegram bot
```

### Testlar

`python manage.py test customers orders` buyrug'i narx hisoblash va Mini App Telegram imzosini tekshiradi. Testlar haqiqiy Telegram yoki OSRM xizmatiga ulanmaydi.

### Mini App'ni ulash

Mini App faqat **HTTPS** manzildan ochiladi. Saytni joylagach, BotFather'da:

`/mybots` → bot → **Bot Settings** → **Menu Button** → `https://your-domain/`

> Mini App sahifasi serverda `webapp/index.html` yo'lidan beriladi — `frontend/index.html` ni shu nom bilan joylang.

---

## 🧰 Texnologiyalar

| Qism | Texnologiya |
|---|---|
| Bot | aiogram 3 |
| Backend | Django 5.2 |
| Baza | SQLite |
| Mini App | HTML, CSS, JavaScript, Telegram WebApp API |
| Xarita | Leaflet + OpenStreetMap |
| Masofa | OSRM |
| Hosting | PythonAnywhere |

---

<div align="center">

Made with ❤️ in Uzbekistan

</div>
