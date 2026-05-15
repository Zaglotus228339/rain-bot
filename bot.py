import asyncio
import logging
import os
from datetime import date, datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import pytz

# ==================== НАСТРОЙКИ ====================

BOT_TOKEN = os.environ["8716585327:AAFUUWFbIax52_TD70wLzh4uAzXOpytd37s"]  # Вставь в Railway: Settings → Variables
USER_CHAT_ID = "1504699125"            # Chat ID получателя

START_DATE = date(2025, 1, 1)

WISHES = [
    "Таня, чтобы холодильник тайно давал тебе премии за выносливость, блять.",
    "Таня, чтобы носки устраивали свидания без твоего участия и приходили счастливыми, охуенно.",
    "Таня, чтобы кофе бодрил, а не орал по утрам, сука.",
    "Таня, чтобы зонтик открывался только для романтики и пиццы, ебать.",
    "Таня, чтобы кот под расписку приносил удачу и тортики, блять.",
    "Таня, чтобы лифт пел хиты и доставлял только хорошие новости, охуенно.",
    "Таня, чтобы будильник давал бонусные пять минут и комплименты, сука.",
    "Таня, чтобы дорожные пробки растворялись в мятном мороженом, ебануть.",
    "Таня, чтобы ботинки возвращались с сувенирами и извинялись за запах, блять.",
    "Таня, чтобы почтовый ящик носил шапку и приносил только счастье, охуенно.",
    "Таня, чтобы твоя тень иногда делала за тебя йогу, сука.",
    "Таня, чтобы зеркала хвалили и не обсуждали твой утренний вид, ебать.",
    "Таня, чтобы пылесос уносил проблемы и возвращал вдохновение, блять.",
    "Таня, чтобы гаджеты перезагружались вместе с плохим настроением, охуенно.",
    "Таня, чтобы чайник свистел только от радости и скидок, сука.",
    "Таня, чтобы лавка у подъезда продавала удачу по акции, ебануть.",
    "Таня, чтобы облака падали паспортами счастья, блять.",
    "Таня, чтобы диван выдавал дипломы за комфорт и обнимал, охуенно.",
    "Таня, чтобы маршрутки пели серенаду и останавливали время, сука.",
    "Таня, чтобы холодильник напоминал «ты красавица» перед выходом, ебать.",
    "Таня, чтобы твои фото смеялись вместе с тобой, блять.",
    "Таня, чтобы лужи отражали не дожди, а обещания приключений, охуенно.",
    "Таня, чтобы зонтики дарили конфетти в дождь и оправдания плохой погоде, сука.",
    "Таня, чтобы твой кошелёк шептал «бери отпуск», ебануть.",
    "Таня, чтобы жизнь была смешной каруселью и постоянно платила чаевые, блять.",
]

# ===================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MOSCOW_TZ = pytz.timezone("Europe/Moscow")


def get_todays_wish():
    today = datetime.now(MOSCOW_TZ).date()
    days_passed = (today - START_DATE).days
    index = days_passed % len(WISHES)
    return WISHES[index], index


async def send_daily_wish(bot: Bot):
    wish, index = get_todays_wish()
    await bot.send_message(chat_id=USER_CHAT_ID, text=wish)
    logger.info(f"Отправлено пожелание #{index + 1}: {wish}")


# --- Команды для ручной отправки ---

async def cmd_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Команда /send <текст> — отправляет произвольное сообщение Тане.
    Пишешь боту: /send Привет, Таня!
    """
    if not context.args:
        await update.message.reply_text("Напиши текст после команды, например:\n/send Привет, Таня!")
        return

    text = " ".join(context.args)
    await context.bot.send_message(chat_id=USER_CHAT_ID, text=text)
    await update.message.reply_text("✅ Отправлено!")
    logger.info(f"Ручная отправка: {text}")


async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /today — отправляет сегодняшнее пожелание прямо сейчас."""
    await send_daily_wish(context.bot)
    await update.message.reply_text("✅ Сегодняшнее пожелание отправлено!")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Команды:\n"
        "/send <текст> — отправить своё сообщение Тане\n"
        "/today — отправить сегодняшнее пожелание прямо сейчас"
    )


async def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Регистрируем команды
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("send", cmd_send))
    app.add_handler(CommandHandler("today", cmd_today))

    # Планировщик — каждый день в 16:00 по Москве
    scheduler = AsyncIOScheduler(timezone=MOSCOW_TZ)
    scheduler.add_job(
        send_daily_wish,
        args=[app.bot],
        trigger=CronTrigger(hour=16, minute=0, timezone=MOSCOW_TZ),
    )

    async with app:
        scheduler.start()
        logger.info("Бот запущен. Пожелания в 16:00 по Москве.")
        await app.start()
        await app.updater.start_polling()
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
