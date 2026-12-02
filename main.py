import asyncio
from email import message
from getpass import getpass
from pathlib import Path

from django.db.models import Model
from django.db.models.fields import return_None
from dotenv import load_dotenv, set_key
import os
import django

from aiogram import Bot, Dispatcher, F
from aiogram.dispatcher.event import telegram
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, KeyboardButton, \
    ReplyKeyboardMarkup, ReplyKeyboardRemove, callback_query
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils import keyboard
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.exceptions import TelegramAPIError
import logging


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from customers.models import Customer

logger = logging.getLogger("taxi_bot")



dp = Dispatcher(events_isolation=SimpleEventIsolation())


MENU_TEXTS = {
    "🚕 Taksi chaqirish",
    "📋 Mening buyurtmalarim",
    "💰 Tariflar",
    "ℹ️ Yordam",
    "⚙️ Sozlamalar",
    "🚕 Вызвать такси",
    "📋 Мои заказы",
    "💰 Тарифы",
    "ℹ️ Помощь",
    "⚙️ Настройки",
}

class Registration(StatesGroup):
    phone = State()

class TaxiOrder(StatesGroup):
    pickup = State()
    destination = State()
    details = State()
    tariff = State()
    confirmation = State()

    

def main_menu(language: str) -> ReplyKeyboardMarkup:
    if language == "ru":
        rows = [
            ["🚕 Вызвать такси"],
            ["📋 Мои заказы", "💰 Тарифы"],
            ["ℹ️ Помощь", "⚙️ Настройки"],
        ]
    else:
        rows = [
            ["🚕 Taksi chaqirish"],
            ["📋 Mening buyurtmalarim", "💰 Tariflar"],
            ["ℹ️ Yordam", "⚙️ Sozlamalar"],
        ]

    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text) for text in row] for row in rows],
        resize_keyboard=True,
    )


@dp.message(CommandStart(), F.chat.type == "private")
async def start_handler(message: Message, state: FSMContext) -> None:

    await state.clear()
    user = message.from_user
    if user is None:
        return

    customer = await Customer.objects.filter(telegram_id=user.id).afirst()
    if customer is not None:
        title = "Главное меню" if customer.language == "ru" else "Asosiy menyu"
        await message.answer(title, reply_markup=main_menu(customer.language))
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🇺🇿 O‘zbekcha",
                    callback_data="lang:uz",
                ),
                InlineKeyboardButton(
                    text="🇷🇺 Русский",
                    callback_data="lang:ru",
                ),
            ],
        ],
    )

    await message.answer(
        "Yo‘lchi taksi botiga xush kelibsiz! 🚕\n"
        "Tilni tanlang / Выберите язык",
        reply_markup=keyboard,
    )

@dp.callback_query(F.data.in_({"lang:uz", "lang:ru"}))
async def select_language(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    message = callback.message
    if not isinstance(message, Message) or message.chat.type != "private":
        return
    language = "uz" if callback.data == "lang:uz" else "ru"
    await state.set_state(Registration.phone)
    await state.update_data(language=language)

    if language == "uz":
        button_text = "📱 Telefon raqamimni yuborish"
        prompt = "Telefon raqamingizni ulashish uchun tugmani bosing"
        selected =  "O‘zbek tili tanlandi ✅"
    else:
        button_text = "📱 Отправить мой номер"
        prompt = "Нажмите кнопку, чтобы поделиться своим номером"
        selected = "Выбран русский язык ✅"

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=button_text, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.edit_text(selected)
    await message.answer(prompt, reply_markup=keyboard)


@dp.message(Registration.phone, F.contact)
async def recieve_phone(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    is_uzbek = data.get("language") == "uz"
    contact = message.contact
    user = message.from_user

    if contact is None or user is None:
        return

    if contact.user_id != user.id:
        await message.answer(
            "Iltimos, tugma orqali o‘z raqamingizni yuboring"
            if is_uzbek else "Пожалуйста, отправьте свой номер через кнопку"
        )
        return

    await Customer.objects.aupdate_or_create(
        telegram_id=user.id,
        defaults={
            "full_name": user.full_name,
            "phone_number": contact.phone_number,
            "language": data["language"],
        },
    )
    await state.clear()
    await message.answer(
        "Telefon raqamingiz qabul qilindi ✅"
        if is_uzbek else "Ваш номер принят ✅",
        reply_markup=main_menu(data["language"]),

    )

@dp.message(
    F.chat.type == "private",
    F.text.in_({"🚕 Taksi chaqirish", "🚕 Вызвать такси"})
)
async def start_order(message: Message, state: FSMContext) -> None:
    user = message.from_user
    if user is None:
        return
    customer = await Customer.objects.filter(telegram_id=user.id).afirst()
    if customer is None:
        await message.answer("Ro‘yxatdan o‘tish uchun /start yuboring.")
        return

    await state.clear()
    await state.set_state(TaxiOrder.pickup)
    await state.update_data(language=customer.language)


    is_russian = customer.language == "ru"
    button_text = "📍 Отправить геолокацию" if is_russian else "📍 Lokatsiyamni yuborish"
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=button_text, request_location=True)]],
        resize_keyboard=True,
    )

    prompt = (
        "Откуда вас забрать? Напишите адрес или отправьте геолокацию"
        if is_russian
        else "Qayerdan olib ketamiz? Manzilni yozing yoki lokatsiyangizni yuboring"
    )
    await message.answer(prompt, reply_markup=keyboard)

@dp.message(TaxiOrder.pickup, ~F.text.in_(MENU_TEXTS))
async def recieve_pickup(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    is_russian = data["language"] == "ru"

    if message.location is not None:
        await state.update_data(
            pickup_latitude=message.location.latitude,
            pickup_longitude=message.location.longitude,
        )

    elif message.text and message.text.strip():
        await state.update_data(pickup_address=message.text.strip())
    else:
        await message.answer(
            "Отправьте адрес или геолокацию."
            if is_russian
            else "Manzilni yozing yoki lokatsiyangizni yuboring."
        )
        return

    await state.set_state(TaxiOrder.destination)
    await message.answer(
        "Куда едем? Напишите адрес или отправьте точку на карте."
        if is_russian
        else "Qayerga boramiz? Manzilni yozing yoki xaritadan nuqta yuboring.",
        reply_markup=ReplyKeyboardRemove(),
    )

@dp.message(TaxiOrder.destination, ~F.text.in_(MENU_TEXTS))
async def receive_destination(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    is_russian = data["language"] == "ru"

    if message.location is not None:
        latitude = message.location.latitude
        longitude = message.location.longitude
        destination = f"📍 {latitude:.5f}, {longitude:.5f}"
        await state.update_data(
            destination_latitude=latitude,
            destination_longitude=longitude,
        )
    elif message.text and message.text.strip():
        destination = message.text.strip()
        await state.update_data(destination_latitude=None, destination_longitude=None)
    else:
        await message.answer(
            "Напишите адрес или отправьте точку на карте."
            if is_russian
            else "Manzilni yozing yoki xaritadan nuqta yuboring."
        )
        return

    pickup = data.get("pickup_address")
    if pickup is None:
        pickup = (
            f"📍 {data['pickup_latitude']:.5f}, "
            f"{data['pickup_longitude']:.5f}"
        )

    await state.update_data(destination_address=destination)
    from orders.pricing import get_route_distance

    data = await state.get_data()
    coordinates = [
        data.get("pickup_latitude"),
        data.get("pickup_longitude"),
        data.get("destination_latitude"),
        data.get("destination_longitude"),
    ]
    await state.update_data(distance_km=None)

    if all(value is not None for value in coordinates):
        await message.answer(
            "Рассчитываем расстояние…"
            if is_russian
            else "Yo‘l masofasi hisoblanmoqda…"
        )

        try:
            distance = await asyncio.to_thread(
                get_route_distance,
                *coordinates,
            )

        except (OSError, ValueError, KeyError, TypeError):
            await message.answer(
                "Не удалось рассчитать маршрут. Отправьте точку назначения ещё раз."
                if is_russian
                else "Yo‘l masofasini olib bo‘lmadi. Borish lokatsiyasini qayta yuboring."
            )
            return

        await state.update_data(distance_km=str(distance))
        await message.answer(
            f"📏 Расстояние по маршруту: {distance} км"
            if is_russian
            else f"📏 Yo‘l bo‘yicha masofa: {distance} km"
        )

    await state.set_state(TaxiOrder.details)

    if is_russian:
        summary = f"Откуда: {pickup}\nКуда: {destination}"
        prompt = "Есть пожелания? Если нет, отправьте -."
    else:
        summary = f"Qayerdan: {pickup}\nQayerga: {destination}"
        prompt = "Qo‘shimcha izohingiz bormi? Bo‘lmasa, - yuboring."

    await message.answer(
        f"{summary}\n\n{prompt}",
        reply_markup=ReplyKeyboardRemove(),
    )

@dp.message(TaxiOrder.details, ~F.text.in_(MENU_TEXTS))
async def recieve_details(message: Message, state: FSMContext) -> None:
    from tariffs.models import Tariff

    data = await state.get_data()
    is_russian = data["language"] == "ru"
    details = (message.text or "").strip()

    if not details:
        await message.answer(
            "Напишите пожелания или отправьте -."
            if is_russian
            else "Izohingizni yozing yoki - yuboring."
        )
        return

    await state.update_data(details="" if details == "-" else details)

    buttons = []
    async for tariff in Tariff.objects.filter(is_active=True).order_by("id"):
        buttons.append([
            InlineKeyboardButton(
                text = (
                    f"{tariff.name} · "
                    f"{tariff.starting_price:,.0f} + "
                    f"{tariff.price_per_km:,.0f}/km"
                ),
                callback_data=f"tariff:{tariff.id}",
            ),
        ])

    if not buttons:
        await message.answer(
            "Активных тарифов пока нет. Попробуйте позже через /start."
            if is_russian
            else "Hozircha faol tariflar yo‘q. Keyinroq /start orqali urinib ko‘ring."
        )
        return
    await state.set_state(TaxiOrder.tariff)
    await message.answer(
        "Выберите тариф. Цены указаны в сумах."
        if is_russian
        else "Tarifni tanlang. Narxlar so‘mda ko‘rsatilgan.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )

@dp.callback_query(TaxiOrder.tariff, F.data.startswith("tariff:"))
async def select_tariff(callback: CallbackQuery, state: FSMContext) -> None:
    from tariffs.models import Tariff
    from decimal import Decimal
    from orders.pricing import calculate_price

    message = callback.message
    if not isinstance(message, Message):
        await callback.answer()
        return


    data = await state.get_data()
    is_russian = data["language"] == "ru"
    tariff_id = callback.data.removeprefix("tariff:")

    if not tariff_id.isdecimal():
        await callback.answer()
        return

    tariff = await Tariff.objects.filter(
        id = int(tariff_id),
        is_active = True,
    ).afirst()

    if tariff is None:
        await callback.answer(
            "Тариф недоступен."
            if is_russian else "Bu tarif hozir faol emas.",
            show_alert=True,
        )
        return

    await callback.answer()
    await state.update_data(
        tariff_id=tariff_id,
        starting_price=str(tariff.starting_price),
        price_per_km=str(tariff.price_per_km),
    )

    distance_value = data.get("distance_km")
    total_price = None

    if distance_value is not None:
        distance = Decimal(distance_value)
        total_price = calculate_price(
            tariff.starting_price,
            tariff.price_per_km,
            distance,
        )

    await state.update_data(
        total_price=str(total_price) if total_price is not None else None,
    )

    pickup = data.get("pickup_address")
    if pickup is None:
        pickup = (
            f"📍 {data['pickup_latitude']:.5f}, "
            f"{data['pickup_longitude']:.5f}"
        )

    details = data.get("details") or "-"

    if  is_russian:
        summary = (
            f"🚕 Ваш заказ\n\n"
            f"Откуда: {pickup}\n"
            f"Куда: {data['destination_address']}\n"
            f"Пожелания: {details}\n"
            f"Тариф: {tariff.name}\n"
            f"Начальная стоимость: {tariff.starting_price:,.0f} сум\n"
            f"За километр: {tariff.price_per_km:,.0f} сум"
        )
        confirm_text = "✅ Подтвердить"
        cancel_text = "❌ Отменить"

    else:
        summary = (
            f"🚕 Buyurtmangiz\n\n"
            f"Qayerdan: {pickup}\n"
            f"Qayerga: {data['destination_address']}\n"
            f"Izoh: {details}\n"
            f"Tarif: {tariff.name}\n"
            f"Boshlang‘ich narx: {tariff.starting_price:,.0f} so‘m\n"
            f"Har kilometr: {tariff.price_per_km:,.0f} so‘m"
        )
        confirm_text = "✅ Tasdiqlash"
        cancel_text = "❌ Bekor qilish"

    if total_price is not None:
        if is_russian:
            summary += (
                f"\n\n📏 Расстояние: {distance} км"
                f"\n💰 Итого: {total_price:,.0f} сум"
            )
        else:
            summary += (
                f"\n\n📏 Masofa: {distance} km"
                f"\n💰 Jami: {total_price:,.0f} so‘m"
            )

    else:summary += (
        "\n\nИтоговая стоимость пока не рассчитана: нужны обе точки на карте."
        if is_russian
        else "\n\nJami narx hali hisoblanmagan: ikkala manzil lokatsiyasi kerak."
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=confirm_text,
                    callback_data="order:confirm",
                ),
                InlineKeyboardButton(
                    text=cancel_text,
                    callback_data="order:cancel",
                ),
            ],
        ],
    )

    await state.set_state(TaxiOrder.confirmation)
    await message.edit_text(summary, reply_markup=keyboard)

@dp.callback_query(TaxiOrder.confirmation, F.data == "order:cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()

    message = callback.message
    if not isinstance(message, Message):
        return

    data = await state.get_data()
    language = data["language"]

    await message.edit_text(
        "Заказ отменён."
        if language == "ru"
        else "Buyurtma bekor qilindi."
    )
    await state.clear()

    await message.answer(
        "Главное меню" if language == "ru" else "Asosiy menyu",
        reply_markup=main_menu(language),
    )


@dp.callback_query(TaxiOrder.confirmation, F.data == "order:confirm")
async def confirm_order(callback: CallbackQuery, state: FSMContext) -> None:
    from orders.models import Order
    from tariffs.models import Tariff

    await callback.answer()
    message = callback.message
    if not isinstance(message, Message):
        return

    data = await state.get_data()
    language = data["language"]
    is_russian = language == "ru"

    customer = await Customer.objects.filter(
        telegram_id=callback.from_user.id,
    ).afirst()

    tariff = await Tariff.objects.filter(
        id=data["tariff_id"],
        is_active = True,
    ).afirst()

    if customer is None or tariff is None:
        await state.clear()
        await message.edit_text(
            "Начните заказ заново через /start."
            if is_russian
            else "Buyurtmani /start orqali qaytadan boshlang."
        )
        return

    order = await Order.objects.acreate(
        distance_km=data.get("distance_km"),
        total_price=data.get("total_price"),
        customer = customer,
        tariff = tariff,
        pickup_address = data.get("pickup_address", ""),
        pickup_latitude=data.get("pickup_latitude"),
        pickup_longitude=data.get("pickup_longitude"),
        destination_address=data["destination_address"],
        destination_latitude=data.get("destination_latitude"),
        destination_longitude=data.get("destination_longitude"),
        details=data.get("details", ""),
        starting_price=data["starting_price"],
        price_per_km=data["price_per_km"],
    )

    logger.info("Buyurtma yaratildi: order_id=%s", order.id)


    await state.clear()
    await message.edit_text(
        f"✅ Заказ #{order.id} принят.\nСтатус: ожидает назначения водителя."
        if is_russian
        else f"✅ Buyurtma #{order.id} qabul qilindi.\nHolati: kutilmoqda."
    )
    await message.answer(
        "Главное меню" if is_russian else "Asosiy menyu",
        reply_markup=main_menu(language),
    )

@dp.callback_query(F.data.startswith("driver:accept:"))
async def accept_order(callback: CallbackQuery, bot: Bot) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("driver:accept:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    updated = await Order.objects.filter(
        id=int(order_id),
        driver__telegram_id=callback.from_user.id,
        driver__is_active=True,
        status=Order.Status.WAITING,
    ).aupdate(status=Order.Status.ASSIGNED)

    if not updated:
        await callback.answer("Buyurtma sizga biriktirilmagan yoki holati o‘zgargan.", show_alert=True)
        return

    await callback.answer("Buyurtma qabul qilindi ✅")
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"✅ Buyurtma #{order_id} qabul qilindi.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🚗 Yo‘lga chiqdim",
                            callback_data=f"driver:on_way:{order_id}",
                        ),
                    ],
                ],
            ),
        )

    order = await Order.objects.select_related("customer", "driver").aget(
        id=int(order_id), driver__telegram_id=callback.from_user.id,
    )
    driver = order.driver
    if order.customer.language == "ru":
        text = (
            f"✅ Заказ #{order.id} принят водителем!\n\n"
            f"Водитель: {driver.full_name}\nТелефон: {driver.phone_number}\n"
            f"Автомобиль: {driver.car_model}\nНомер: {driver.car_number}"
        )
    else:
        text = (
            f"✅ Buyurtma #{order.id} haydovchi tomonidan qabul qilindi!\n\n"
            f"Haydovchi: {driver.full_name}\nTelefon: {driver.phone_number}\n"
            f"Mashina: {driver.car_model}\nDavlat raqami: {driver.car_number}"
        )
    try:
        await bot.send_message(chat_id=order.customer.telegram_id, text=text)
    except TelegramAPIError:
        if isinstance(callback.message, Message):
            await callback.message.answer("Buyurtma saqlandi. Mijozga xabar yuborilmadi.")


@dp.callback_query(F.data.startswith("driver:reject:"))
async def reject_order(callback: CallbackQuery) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("driver:reject:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    updated = await Order.objects.filter(
        id=int(order_id),
        driver__telegram_id=callback.from_user.id,
        driver__is_active=True,
        status=Order.Status.WAITING,
    ).aupdate(driver=None, status=Order.Status.WAITING)
    if not updated:
        await callback.answer("Buyurtma sizga biriktirilmagan yoki holati o‘zgargan.", show_alert=True)
        return

    await callback.answer("Buyurtma rad etildi.")
    if isinstance(callback.message, Message):
        await callback.message.edit_text(f"❌ Buyurtma #{order_id} rad etildi.")


@dp.callback_query(F.data.startswith("driver:on_way:"))
async def driver_on_way(callback: CallbackQuery, bot: Bot) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("driver:on_way:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    updated = await Order.objects.filter(
        id=int(order_id),
        driver__telegram_id=callback.from_user.id,
        status=Order.Status.ASSIGNED,
    ).aupdate(status=Order.Status.ON_THE_WAY)

    if not  updated:
        await callback.answer(
            "Buyurtma sizga biriktirilmagan yoki holati o‘zgargan",
            show_alert=True,
        )
        return

    await callback.answer("Holat yangilnadi✅")

    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"🚗 Buyurtma #{order_id}: yo‘ldasiz.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="📍 Yetib keldim",
                            callback_data=f"driver:arrived:{order_id}",
                        ),
                    ],
                ],
            ),
        )

    order = await Order.objects.select_related("customer").aget(
        id=int(order_id)
    )

    text = (
        f"🚗 Водитель выехал по вашему заказу #{order.id}."
        if order.customer.language == "ru"
        else f"🚗 Buyurtma #{order.id}: haydovchi siz tomon yo‘lga chiqdi"
    )

    try:
        await bot.send_message(
            chat_id=order.customer.telegram_id,
            text=text,
        )
    except TelegramAPIError:
        if isinstance(callback.message, Message):
            await callback.message.answer(
                "Holat saqlandi. Mijozga xabar yuborilmadi."
            )

@dp.callback_query(F.data.startswith("driver:arrived:"))
async def driver_arrived(callback: CallbackQuery, bot: Bot) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("driver:arrived:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    updated = await Order.objects.filter(
        id=int(order_id),
        driver__telegram_id=callback.from_user.id,
        status=Order.Status.ON_THE_WAY,
    ).aupdate(status=Order.Status.ARRIVED)

    if not updated:
        await callback.answer(
            "Buyurtma sizga biriktirilmagan yoki holati o‘zgargan.",
            show_alert=True,
        )
        return

    await callback.answer("Holat yangilandi ✅")
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"📍 Buyurtma #{order_id}: yetib keldingiz.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🏁 Safar tugadi",
                            callback_data=f"driver:complete:{order_id}",
                        ),
                    ],
                ],
            ),
        )


    order = await Order.objects.select_related("customer").aget(
        id=int(order_id)
    )

    text = (
        f"📍 Водитель прибыл по вашему заказу #{order.id}."
        if order.customer.language == "ru"
        else f"📍 Buyurtma #{order.id}: haydovchi yetib keldi!"
    )

    try:
        await bot.send_message(
            chat_id=order.customer.telegram_id,
            text=text,
        )
    except TelegramAPIError:
        if isinstance(callback.message, Message):
            await callback.message.answer(
                "Holat saqlandi. Mijozga xabar yuborilmadi."
            )


@dp.callback_query(F.data.startswith("driver:complete:"))
async def complete_order(callback: CallbackQuery, bot: Bot) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("driver:complete:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    updated = await Order.objects.filter(
        id=int(order_id),
        driver__telegram_id=callback.from_user.id,
        status=Order.Status.ARRIVED,

    ).aupdate(status=Order.Status.COMPLETED)

    if not updated:
        await callback.answer(
            "Buyurtma sizga biriktirilmagan yoki holati o‘zgargan.",
            show_alert=True,
        )
        return

    logger.info("Safar tugallandi: order_id=%s", order_id)

    await callback.answer("Safar tugallandi ✅")

    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"🏁 Buyurtma #{order_id}: safar tugallandi."
        )

    order = await Order.objects.select_related("customer").aget(
        id=int(order_id),
    )

    text =(
        f"🏁 Поездка по заказу #{order.id} завершена. Спасибо!"
        if order.customer.language == "ru"
        else f"🏁 Buyurtma #{order.id}: safaringiz tugallandi. Rahmat!"
    )

    try:
        await bot.send_message(
            chat_id=order.customer.telegram_id,
            text=text,

        )
    except TelegramAPIError:
        if isinstance(callback.message, Message):
            await callback.message.answer(
                "Holat saqlandi. Mijozga xabar yuborilmadi."
            )


@dp.message(
    F.chat.type == "private",
    F.text.in_({"📋 Mening buyurtmalarim", "📋 Мои заказы"}),
)
async def my_orders(message: Message) -> None:
    from orders.models import Order

    user = message.from_user
    if user is None:
        return

    customer = await Customer.objects.filter(
        telegram_id=user.id,

    ).afirst()

    if customer is None:
        await message.answer("Ro‘yxatdan o‘tish uchun /start yuboring.")
        return

    is_russian = customer.language == "ru"

    russian_statuses = {
        Order.Status.WAITING: "Ожидает",
        Order.Status.ASSIGNED: "Водитель назначен",
        Order.Status.ON_THE_WAY: "В пути",
        Order.Status.ARRIVED: "Водитель прибыл",
        Order.Status.COMPLETED: "Завершён",
        Order.Status.CANCELLED: "Отменён",
    }

    orders = Order.objects.filter(
        customer=customer,

    ).select_related("tariff").order_by("-created_at", "-id")[:5]

    summaries = []
    async for order in orders:
        pickup = order.pickup_address
        if not pickup:
            pickup = (f"📍 {order.pickup_latitude:.5f}, "
                f"{order.pickup_longitude:.5f}")

        status = (
            russian_statuses.get(order.status, order.status)
            if is_russian
            else order.get_status_display()

        )

        if is_russian:
            summary = (
                f"🚕 Заказ #{order.id}\n"
                f"Откуда: {pickup}\n"
                f"Куда: {order.destination_address}\n"
                f"Тариф: {order.tariff.name}\n"
                f"Статус: {status}"
            )

        else:
            summary = (
                f"🚕 Buyurtma #{order.id}\n"
                f"Qayerdan: {pickup}\n"
                f"Qayerga: {order.destination_address}\n"
                f"Tarif: {order.tariff.name}\n"
                f"Holati: {status}"
            )

        if order.distance_km is not None:
            label = "Расстояние" if is_russian else "Masofa"
            unit  = "км" if is_russian else "km"
            summary += f"\n📏 {label}: {order.distance_km} {unit}"

        if order.total_price is not None:
            label = "Итого" if is_russian else "Jami"
            currency = "сум" if is_russian else "so‘m"
            summary += f"\n💰 {label}: {order.total_price:,.0f} {currency}"

        summaries.append((order.id, order.status, summary))

    if not summaries:
        await message.answer(
            "У вас пока нет заказов."
            if is_russian
            else "Sizda hali buyurtmalar yo‘q."
        )
        return


    for order_id, status, summary in summaries:
        keyboard = None

        if status == Order.Status.WAITING:
            keyboard = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="❌ Отменить заказ" if is_russian
                            else "❌ Buyurtmani bekor qilish",
                            callback_data=f"customer:cancel:{order_id}",
                        ),
                    ],
                ],
            )

        await message.answer(summary, reply_markup=keyboard)


@dp.message(
    F.chat.type == "private",
    F.text.in_({"💰 Tariflar", "💰 Тарифы"}),

)
async def show_tariffs(message: Message) -> None:
    from tariffs.models import Tariff

    user = message.from_user
    if user is None:
        return

    customer = await Customer.objects.filter(
        telegram_id=user.id,
    ).afirst()

    if customer is None:
        await message.answer("Ro‘yxatdan o‘tish uchun /start yuboring.")
        return

    is_russian = customer.language == "ru"
    found = False

    async for tariff in Tariff.objects.filter(is_active=True).order_by("-id"):
        found = True

        if is_russian:
            text = ( f"🚕 {tariff.name}\n\n"
                f"Начальная стоимость: {tariff.starting_price:,.0f} сум\n"
                f"За километр: {tariff.price_per_km:,.0f} сум")

        else:
            text = (
                f"🚕 {tariff.name}\n\n"
                f"Boshlang‘ich narx: {tariff.starting_price:,.0f} so‘m\n"
                f"Har kilometr: {tariff.price_per_km:,.0f} so‘m"
            )

        await message.answer(text)

    if not found:
        await message.answer(
            "Активных тарифов пока нет."
            if is_russian
            else "Hozircha faol tariflar yo‘q."
        )

@dp.message(
    F.chat.type == "private",
    F.text.in_({"ℹ️ Yordam", "ℹ️ Помощь"}),

)
async def show_help(message: Message) -> None:

    user = message.from_user
    if user is None:
        return

    customer = await Customer.objects.filter(
        telegram_id=user.id,
    ).afirst()

    if customer is None:
        await message.answer("Ro‘yxatdan o‘tish uchun /start yuboring.")
        return

    if customer.language == "ru":
        text = (
            "ℹ️ Как пользоваться ботом\n\n"
            "🚕 Вызвать такси — укажите адреса, выберите тариф "
            "и подтвердите заказ.\n\n"
            "📋 Мои заказы — последние 5 заказов и их статусы.\n\n"
            "💰 Тарифы — начальная стоимость и цена за километр.\n\n"
            "После принятия заказа вы получите данные водителя.\n\n"
            "/start — вернуться в главное меню."
        )

    else:
        text = (
            "ℹ️ Botdan foydalanish\n\n"
            "🚕 Taksi chaqirish — manzillarni kiriting, tarifni "
            "tanlang va buyurtmani tasdiqlang.\n\n"
            "📋 Mening buyurtmalarim — oxirgi 5 ta buyurtma va ularning holati.\n\n"
            "💰 Tariflar — boshlang‘ich va har kilometr narxi.\n\n"
            "Haydovchi buyurtmani qabul qilgach, uning ma’lumotlari keladi.\n\n"
            "/start — asosiy menyuga qaytish."
        )

    await message.answer(text)

@dp.message(
    F.chat.type == "private",
    F.text.in_({"⚙️ Sozlamalar", "⚙️ Настройки"}),

)
async def show_settings(message: Message) -> None:
    user = message.from_user
    if user is None:
        return

    customer = await Customer.objects.filter(
        telegram_id=user.id,
    ).afirst()

    if customer is None:
        await message.answer("Ro‘yxatdan o‘tish uchun /start yuboring.")
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🇺🇿 O‘zbekcha",
                    callback_data="settings:language:uz",
                ),
                InlineKeyboardButton(
                    text="🇷🇺 Русский",
                    callback_data="settings:language:ru",
                ),
            ],
        ],
    )

    await message.answer(
        "Выберите язык:" if customer.language == "ru" else "Tilni tanlang:",
        reply_markup=keyboard,
    )

@dp.callback_query(
    F.message.chat.type == "private",
    F.data.in_({"settings:language:uz", "settings:language:ru"}),
)
async def change_language(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    message = callback.message
    if not isinstance(message, Message):
        await callback.answer()
        return

    language = callback.data.rsplit(":", 1)[-1]
    updated = await Customer.objects.filter(
        telegram_id=callback.from_user.id,
    ).aupdate(language=language)

    if not updated:
        await callback.answer(
            "Ro‘yxatdan o‘tish uchun /start yuboring.",
            show_alert=True,
        )
        return

    await state.clear()
    await callback.answer()
    await message.edit_text(
        "Язык изменён ✅" if language == "ru" else "Til o‘zgartirildi ✅"
    )
    await message.answer(
        "Главное меню" if language == "ru" else "Asosiy menyu",
        reply_markup=main_menu(language),
    )
@dp.callback_query(
    F.message.chat.type == "private",
    F.data.startswith("customer:cancel:"),
)
async def cancel_saved_order(callback: CallbackQuery) -> None:
    from orders.models import Order

    order_id = callback.data.removeprefix("customer:cancel:")
    if not order_id.isdecimal():
        await callback.answer()
        return

    customer = await Customer.objects.filter(
        telegram_id=callback.from_user.id,
    ).afirst()

    if customer is None:
        await callback.answer("/start", show_alert=True)
        return

    is_russian = customer.language == "ru"

    updated = await Order.objects.filter(
        id=int(order_id),
        customer=customer,
        status=Order.Status.WAITING,

    ).aupdate(status=Order.Status.CANCELLED)

    if not updated:
        await callback.answer(
            "Заказ уже изменён. Откройте список заказов заново."
            if is_russian

            else "Buyurtma holati o‘zgargan. Buyurtmalar ro‘yxatini qayta oching.",
            show_alert=True,

        )
        return

    await callback.answer()

    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"❌ Заказ #{order_id} отменён."
            if is_russian
            else f"❌ Buyurtma #{order_id} bekor qilindi."
        )




async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    env_path = Path(__file__).resolve().with_name(".env")
    load_dotenv(env_path)
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        token = getpass("BotFather tokenini kiriting: ").strip()
        Bot(token=token)
        set_key(str(env_path), "BOT_TOKEN", token)

    bot = Bot(token=token)
    await dp.start_polling(bot)



if __name__ == "__main__":
    asyncio.run(main())



