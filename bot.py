import asyncio
import json
import os
import sys
import logging
import traceback
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.enums import ParseMode

# Секреты берутся из переменных окружения (поля Env Vars в Render/Railway).
# Для локального запуска можно положить их в файл .env или задать в системе.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8900009871:AAFAcX_6S35VD_iAQPEWvaDlH2G5go8CuIY")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "707673105"))

# Всё относительно папки проекта — работает в любой среде.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "bot_data.json")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")
ERROR_LOG_FILE = os.path.join(BASE_DIR, "bot_errors.log")

# Ссылка на доступ к курсу после оплаты (заменить на реальную)
COURSE_LINK = os.environ.get("COURSE_LINK", "https://t.me/Vssergo")

# Бесплатные SFX-звуки перед покупкой
SFX_LINK = "https://disk.yandex.ru/d/aafJDGT8mmMZqA"

# Платёжные ссылки
PAY_SPEED = "https://payform.ru/qndf6oF/"      # Speed Ramp 9900
PAY_BUSINESS = "https://payform.ru/5udf6qO/"   # Ролики для бизнеса 14900
PAY_COMBO = "https://payform.ru/47df6sP/"      # Комбо 19900
MENTOR_LINK = "https://t.me/Vssergo?text=%D0%BF%D1%80%D0%B8%D0%B2%D0%B5%D1%82%2C%20%D1%8F%20%D1%85%D0%BE%D1%87%D1%83%20%D0%BD%D0%B0%D1%83%D1%87%D0%B8%D1%82%D1%81%D1%8F%20%D1%81%D0%BE%D0%B7%D0%B4%D0%B0%D0%B2%D0%B0%D1%82%D1%8C%20%D0%BA%D1%80%D0%B0%D1%81%D0%B8%D0%B2%D1%8B%D0%B5%20%D0%B8%20%D0%BF%D1%80%D0%BE%D0%B4%D0%B0%D1%8E%D1%89%D0%B8%D0%B5%20%D0%B2%D0%B8%D0%B4%D0%B5%D0%BE%20%D0%BF%D0%BE%D0%B4%20%D1%82%D0%B2%D0%BE%D0%B8%D0%BC%20%D0%BD%D0%B0%D1%81%D1%82%D0%B0%D0%B2%D0%BD%D0%B8%D1%87%D0%B5%D1%81%D1%82%D0%B2%D0%BE%D0%BC%20%21"

# ---------- Логирование ----------
LOG_FORMAT = logging.Formatter(
    "%(asctime)s %(levelname)s [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def setup_logging():
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(LOG_FORMAT)
    root.addHandler(console)

    file_h = RotatingFileHandler(
        LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_h.setFormatter(LOG_FORMAT)
    root.addHandler(file_h)

    err_h = RotatingFileHandler(
        ERROR_LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    err_h.setLevel(logging.ERROR)
    err_h.setFormatter(LOG_FORMAT)
    root.addHandler(err_h)


setup_logging()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def notify_admin(text: str, bot_instance: Bot | None = None):
    """Уведомление админу; не падает, если и отправка сломана."""
    try:
        target = bot_instance or bot
        await target.send_message(ADMIN_ID, text)
    except Exception as e:
        logging.error("Не удалось уведомить админа: %s", traceback.format_exc())


def exc_text(exc: BaseException) -> str:
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))

# Шоурил-приветствие: авто-проигрывание (GIF), цикл
INTRO_VIDEO_ID = "BAACAgIAAxkDAANAaxh3TVqySq0IeZQRov6ELjivtjYAAiqqAAJXCshIR-irjCkpbTQ9BA"

# Видео курса Speed Ramp
SPEED_RAMP_VIDEO_ID = "BAACAgIAAxkDAANEaxh5HdIKPxwCtbv7dAeC3Soxsp8AAjWqAAJXCshIcr7aDM0HOXI9BA"

# Видео курса Ролики для бизнеса
BUSINESS_VIDEO_ID = "BAACAgIAAxkDAANIaxh6EHcT6OLSeM9xjOUc6duunM4AAjmqAAJXCshIQrbA9J3hXpI9BA"

# Видео после кнопки Старт в курсе Ролики для бизнеса
BUSINESS_START_VIDEO_ID = "BAACAgIAAxkDAAOGaxiD6VkJZzjTsZi0xXTSnIh0f5MAAl-qAAJXCshIauQTqmIBaSA9BA"

# Видео курса Комбо
COMBO_VIDEO_ID = "BAACAgIAAxkDAANzaxh_RlMsCvA0eg1ZuD-mjXxM5FkAAkiqAAJXCshIRDw8cmHvpFA9BA"

COMBO_TEXT = (
    "От 0 до профи за 20 уроков: разбор оборудования, настройка камеры, "
    "подготовка сценария, логика монтажа, а также съёмка. Всё это будет "
    "в большом обучении от нуля до профи за 20 уроков."
)

SPEED_RAMP_TEXT = (
    "В этом обучении я собрал полную базу для монтажа: начиная от оборудования, "
    "изучения программы от и до — таких как Премьер Про и Adobe After Effects, "
    "и конечно же самой съёмке. Если ты действительно будешь учиться — нажимай «Старт»."
)

BUSINESS_TEXT = (
    "В этом обучении собрано знание как подготавливать, как монтировать и как создавать "
    "ролики, которые залетают. В моём портфолио только за последнюю неделю есть 3 ролика, "
    "которые принесли моим клиентам более 20к целевых просмотров и более 500 комментариев "
    "с запросом. Тут меньше про то, как снимать объект — тут про то, как работать "
    "с текстом и вниманием зрителя."
)

INTRO_TEXT = (
    "Привет! Меня зовут Сергей, я оператор-постановщик. За плечами куча проектов "
    "— от ТВ до съёмок заводов и пароходов. Сейчас я снимаю ролики для бизнеса "
    "и хочу делиться своими навыками: дать тебе удочку, чтобы ты с ней нашёл "
    "свою рыбу, а не повторял за мной или ещё за кем-то его стиль."
)

LEARN_BUTTON_TEXT = "Я хочу научиться видеосъёмке"

COURSES = [
    (
        "speed_ramp",
        "Speed Ramp — съёмка и монтаж",
        "Speed Ramp: как снимать и монтировать ускорения и плавные смены темпа, чтобы ролик держал внимание.",
    ),
    (
        "business",
        "Ролики для бизнеса",
        "Ролики для бизнеса: как снимать продающие видео для компаний и зарабатывать на этом.",
    ),
    (
        "combo",
        "Комбо — от 0 до профи в своей сфере",
        "Комбо: с нуля до профи в своей сфере — полный путь от базовых съёмок до уверенного монтажа.",
    ),
    (
        "combo_plus",
        "Комбо + личное наставничество + 4 созвона",
        "Комбо + личное наставничество: 4 созвона со мной, разбор твоих работ и ответы на вопросы.",
    ),
]


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            data = json.load(f)
    else:
        data = {}
    # Гарантируем структуру даже для старых баз
    data.setdefault("users", {})
    data.setdefault("selections", {})
    data.setdefault("msgs", {})
    data.setdefault("stats", {
        "unique_users": 0,      # уникальные /start
        "course_picks": 0,      # всего выборов курса
        "buy_clicks": 0,        # нажатий «Приобрести»
        "first_at": None,
        "last_at": None,
    })
    return data


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_or_create_user(data, message: types.Message):
    uid = str(message.from_user.id)
    is_new = uid not in data["users"]
    if is_new:
        data["users"][uid] = {
            "name": message.from_user.full_name or message.from_user.username or uid,
            "username": message.from_user.username,
            "approved": False,
            "course": None,
        }
        save_data(data)
    return uid, is_new


# Трекинг сообщений бота: chat_id -> [message_id], хранится в bot_data.json
def remember(msg):
    if not (msg and msg.chat and msg.message_id):
        return
    data = load_data()
    cid = str(msg.chat.id)
    ids = data["msgs"].setdefault(cid, [])
    if msg.message_id not in ids:
        ids.append(msg.message_id)
    save_data(data)


async def clear_chat(chat_id: int):
    """Удаляет все сообщения бота в чате и чистит трекер."""
    data = load_data()
    ids = data["msgs"].pop(str(chat_id), [])
    save_data(data)
    for mid in ids:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=mid)
        except Exception:
            pass


@dp.message(Command("start"))
async def start(message: types.Message):
    data = load_data()
    uid, is_new = get_or_create_user(data, message)
    if is_new:
        data["stats"]["unique_users"] += 1
        data["stats"]["last_at"] = datetime.now(timezone.utc).isoformat()
        if data["stats"]["first_at"] is None:
            data["stats"]["first_at"] = data["stats"]["last_at"]
        save_data(data)
        tag = f"@{message.from_user.username}" if message.from_user.username else (message.from_user.full_name or uid)
        logging.info("Новый пользователь: %s (id: %s)", tag, uid)
        try:
            await notify_admin(f"🎉 Новый посетитель бота: {tag} (id: {uid})")
        except Exception:
            pass
    kb = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(text=LEARN_BUTTON_TEXT, callback_data="menu_courses")]
        ]
    )
    remember(await bot.send_animation(
        chat_id=message.chat.id,
        animation=INTRO_VIDEO_ID,
    ))
    remember(await message.answer(INTRO_TEXT, reply_markup=kb))


@dp.callback_query(lambda c: c.data == "menu_courses")
async def menu_courses(call: types.CallbackQuery):
    kb = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(text=f"• {title}", callback_data=f"course_{key}")]
            for key, title, _ in COURSES
        ] + [
            [
                types.InlineKeyboardButton(text="← Назад", callback_data="nav_back"),
            ]
        ]
    )
    text = "Отлично! Выбери направление, которое тебе заходит 👇"
    try:
        # Если сообщение текстовое — просто редактируем
        await call.message.edit_text(text, reply_markup=kb)
        remember(call.message)
    except Exception:
        # Если это видео/медиа (кнопка на видео) — удаляем и шлём новое меню
        try:
            await call.message.delete()
        except Exception:
            pass
        remember(await call.message.answer(text, reply_markup=kb))
    await call.answer()


@dp.callback_query(lambda c: c.data in ("nav_back", "nav_start"))
async def nav(call: types.CallbackQuery):
    kb = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(text=LEARN_BUTTON_TEXT, callback_data="menu_courses")]
        ]
    )
    await call.message.edit_text(INTRO_TEXT, reply_markup=kb)
    await call.answer()


@dp.callback_query(lambda c: c.data and c.data.startswith("course_"))
async def course_selected(call: types.CallbackQuery):
    key = call.data.replace("course_", "")
    course = next((c for c in COURSES if c[0] == key), None)
    if not course:
        await call.answer("Не нашёл такой курс")
        return
    _, title, desc = course

    data = load_data()
    uid = str(call.from_user.id)
    user = data["users"].get(uid)
    if not user:
        return
    user["course"] = key
    data["selections"][uid] = title
    data["stats"]["course_picks"] += 1
    save_data(data)

    tag = f"@{user['username']}" if user["username"] else user["name"]
    # Без уведомлений: выбор сохраняется в bot_data.json
    logging.info("Выбран курс: %s — %s (id: %s)", title, tag, uid)

    # Стираем весь предыдущий диалог (все сообщения и видео бота)
    await clear_chat(call.message.chat.id)

    if key == "speed_ramp":
        # Speed Ramp: видео + текст + кнопка Старт (оплата)
        remember(await call.message.answer(SPEED_RAMP_TEXT))
        remember(await call.message.answer_animation(
            SPEED_RAMP_VIDEO_ID,
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        types.InlineKeyboardButton(text="Старт", callback_data="start_payment"),
                    ],
                    [
                        types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses"),
                    ],
                ]
            ),
        ))
        await call.answer()
        return

    if key == "business":
        # Ролики для бизнеса: видео + текст + кнопка Старт (оплата)
        remember(await call.message.answer(BUSINESS_TEXT))
        remember(await call.message.answer_animation(
            BUSINESS_VIDEO_ID,
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        types.InlineKeyboardButton(text="Старт", callback_data="start_payment"),
                    ],
                    [
                        types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses"),
                    ],
                ]
            ),
        ))
        await call.answer()
        return

    if key == "combo":
        # Комбо: один текст + одно видео + кнопка Старт в конце
        remember(await call.message.answer(COMBO_TEXT))
        remember(await call.message.answer_animation(
            COMBO_VIDEO_ID,
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        types.InlineKeyboardButton(text="Старт", callback_data="start_payment"),
                    ],
                    [
                        types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses"),
                    ],
                ]
            ),
        ))
        await call.answer()
        return

    # Комбо / комбо+ и остальные курсы без видео
    remember(await call.message.answer(
        f"🔥 {title} — отличный выбор!\n\n{desc}\n\n"
        f"Я получил твою заявку и скоро напишу тебе в личку с деталями.",
        reply_markup=types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses"),
                ]
            ]
        ),
    ))
    await call.answer()


@dp.callback_query(lambda c: c.data == "start_payment")
async def start_payment(call: types.CallbackQuery):
    data = load_data()
    uid = str(call.from_user.id)
    data["selections"][uid] = data["selections"].get(uid) or "Speed Ramp"
    save_data(data)
    # Кнопка стоит на видео — edit_text нельзя, удаляем видео и шлём новое
    try:
        await call.message.delete()
    except Exception:
        pass

    user = data["users"].get(uid)
    course_key = (user or {}).get("course")

    # В курсе Ролики для бизнеса — выдаём ролик + оплата
    if course_key == "business":
        remember(await call.message.answer(
            "Смотри вступление 👇",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
                ]
            ),
        ))
        remember(await call.message.answer_animation(
            BUSINESS_START_VIDEO_ID,
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [types.InlineKeyboardButton(text="Скачать бесплатные SFX Звуки 🎧", url=SFX_LINK)],
                    [types.InlineKeyboardButton(text="Приобрести за 14900 ₽ вместо 29000 ₽", url=PAY_BUSINESS)],
                    [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
                ]
            ),
        ))
        await call.answer()
        return

    # Speed Ramp
    if course_key == "speed_ramp":
        remember(await call.message.answer(
            "Полная база монтажа: оборудование, Premiere Pro и After Effects от и до + сама съёмка.",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [types.InlineKeyboardButton(text="Скачать бесплатные SFX Звуки 🎧", url=SFX_LINK)],
                    [types.InlineKeyboardButton(text="Приобрести за 9900 ₽", url=PAY_SPEED)],
                    [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
                ]
            ),
        ))
        await call.answer()
        return

    # Комбо
    if course_key == "combo":
        remember(await call.message.answer(
            "От 0 до профи за 20 уроков: оборудование, настройка камеры, сценарий, логика монтажа и съёмка.",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [types.InlineKeyboardButton(text="Скачать бесплатные SFX Звуки 🎧", url=SFX_LINK)],
                    [types.InlineKeyboardButton(text="Приобрести за 19900 ₽", url=PAY_COMBO)],
                    [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
                ]
            ),
        ))
        await call.answer()
        return

    # Комбо + личное наставничество
    if course_key == "combo_plus":
        remember(await call.message.answer(
            "Личное наставничество: 4 созвона со мной, разбор твоих работ и ответы на вопросы. Напиши мне — обсудим всё лично.",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[
                    [types.InlineKeyboardButton(text="Скачать бесплатные SFX Звуки 🎧", url=SFX_LINK)],
                    [types.InlineKeyboardButton(text="Написать Сергею 💬", url=MENTOR_LINK)],
                    [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
                ]
            ),
        ))
        await call.answer()
        return

    remember(await call.message.answer(
        "Выбери курс из меню, чтобы увидеть предложение 👇",
        reply_markup=types.InlineKeyboardMarkup(
            inline_keyboard=[
                [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
            ]
        ),
    ))
    await call.answer()


@dp.callback_query(lambda c: c.data == "buy_business")
async def buy_business(call: types.CallbackQuery):
    data = load_data()
    uid = str(call.from_user.id)
    user = data["users"].get(uid) or {}
    tag = f"@{user['username']}" if user.get("username") else (user.get("name") or uid)
    data["selections"][uid] = "Ролики для бизнеса (оплата)"
    data["stats"]["buy_clicks"] += 1
    if user:
        user["approved"] = True
    save_data(data)

    # Уведомление админу о намерении купить
    try:
        await notify_admin(
            f"💳 НАМЕРЕНИЕ КУПИТЬ — Ролики для бизнеса\n\n"
            f"Кто: {tag}\nID: {uid}\n"
            f"Курс: 14900 ₽ вместо 29000 ₽\n\n"
            f"Подтвердить оплату и дать доступ: /approve {uid}"
        )
    except Exception:
        pass

    # Чистим чат — остаётся только финальное сообщение
    await clear_chat(call.message.chat.id)
    remember(await call.message.answer(
        "Отлично! Ссылка на оплату появится здесь чуть позже 👀",
        reply_markup=types.InlineKeyboardMarkup(
            inline_keyboard=[
                [types.InlineKeyboardButton(text="← К выбору", callback_data="menu_courses")],
            ]
        ),
    ))
    await call.answer()


@dp.message(Command("pending"))
async def pending(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    data = load_data()
    pend = [uid for uid, u in data["users"].items() if not u["approved"]]
    if not pend:
        await message.answer("Нет ожидающих подтверждения.")
        return
    lines = ["Ожидают подтверждения:"]
    for uid in pend:
        u = data["users"][uid]
        tag = f"@{u['username']}" if u["username"] else u["name"]
        course = data["selections"].get(uid, "не выбрал")
        lines.append(f"• {tag} — {course} — id: {uid}")
    await message.answer("\n".join(lines))


@dp.message(Command("users"))
async def users(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    data = load_data()
    if not data["users"]:
        await message.answer("Нет пользователей.")
        return
    lines = ["Все пользователи:"]
    for uid, u in data["users"].items():
        tag = f"@{u['username']}" if u["username"] else u["name"]
        course = data["selections"].get(uid, "—")
        lines.append(f"{tag} — {course} — id: {uid}")
    await message.answer("\n".join(lines))


@dp.message(Command("stats"))
async def stats(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    data = load_data()
    s = data["stats"]
    lines = [
        "📊 Статистика бота:",
        f"👥 Уникальных посетителей: {s['unique_users']}",
        f"🎯 Выборов курса: {s['course_picks']}",
        f"💳 Нажатий «Приобрести»: {s['buy_clicks']}",
    ]
    if s.get("first_at"):
        lines.append(f"Первый визит: {s['first_at'][:16].replace('T', ' ')}")
    if s.get("last_at"):
        lines.append(f"Последний визит: {s['last_at'][:16].replace('T', ' ')}")
    if data.get("stats_updated_at"):
        lines.append(f"Обновлено: {data['stats_updated_at']}")
    await message.answer("\n".join(lines))


@dp.message(Command("approve"))
async def approve(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Напиши: /approve <айди пользователя>")
        return
    target_uid = parts[1].strip()

    data = load_data()
    if target_uid not in data["users"]:
        await message.answer(f"Пользователь с id {target_uid} не найден.")
        return

    data["users"][target_uid]["approved"] = True
    save_data(data)

    try:
        await bot.send_message(
            int(target_uid),
            f"✅ Оплата подтверждена! Ссылка на курс:\n{COURSE_LINK}",
        )
        await message.answer(f"Доступ выдан пользователю {target_uid} ✅")
    except Exception as e:
        logging.error("Ошибка при отправке доступа %s: %s", target_uid, exc_text(e))
        await message.answer(f"Ошибка при отправке {target_uid}: {e}")


@dp.message(Command("testerror"))
async def testerror(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    raise RuntimeError("TEST_ERROR: искусственная ошибка для проверки уведомлений")


@dp.message()
async def any_message(message: types.Message):
    if message.from_user.id == ADMIN_ID:
        return
    data = load_data()
    uid, is_new = get_or_create_user(data, message)
    user = data["users"][uid]
    tag = f"@{user['username']}" if user["username"] else (user["name"] or uid)
    await bot.send_message(
        ADMIN_ID,
        f"📩 Новое сообщение от {tag} (id: {uid}):\n«{message.text}»",
    )
    await message.answer("Принял, передал Сергею. Он ответит в ближайшее время.")


# ---------- Глобальный перехват ошибок обработчиков ----------
async def errors_observer(event, **kwargs):
    """aiogram errors observer: логирует исключение и уведомляет админа."""
    exc = getattr(event, "exception", None)
    if exc is None:
        exc = event
    text = exc_text(exc)
    logging.error("Ошибка при обработке апдейта:\n%s", text)
    try:
        await notify_admin(f"⚠️ Ошибка в боте:\n{text[-1500:]}")
    except Exception:
        pass


dp.errors.register(errors_observer)


async def main():
    """Поллинг с автоперезапуском и уведомлением админа при падении."""
    attempts = 0
    while True:
        try:
            await dp.start_polling(bot)
            return
        except Exception as e:
            attempts += 1
            text = exc_text(e)
            logging.error("Поллинг упал (попытка %s):\n%s", attempts, text)
            try:
                await notify_admin(
                    f"🚨 Поллинг бота упал (попытка {attempts}):\n{str(e)[:300]}\n"
                    f"Перезапускаю через 5 секунд."
                )
            except Exception:
                pass
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
