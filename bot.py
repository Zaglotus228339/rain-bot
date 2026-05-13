import time, requests, schedule, threading
from datetime import datetime


BOT_TOKEN = "8538435100:AAHE2bdB6OZsx19IU7sOsHMuwsWqwvMMQbM"
LAT       = "54.9885"
LON       = "73.3242"
CITY_NAME = "Омск"
THRESHOLD = 70

# ID владельца — только ему приходят уведомления о дожде
OWNER_ID  = "5292612901"

notified = False


def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)


def get_updates(offset=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    params = {"timeout": 30}
    if offset:
        params["offset"] = offset
    r = requests.get(url, params=params, timeout=35)
    return r.json()


def get_rain_forecast():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&hourly=precipitation_probability,precipitation"
        "&forecast_days=1"
        "&timezone=auto"
    )
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()


def get_current_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,relative_humidity_2m,wind_speed_10m,"
        "weather_code,apparent_temperature,precipitation"
        "&timezone=auto"
    )
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()


def weather_code_to_emoji(code):
    if code == 0:
        return "☀️ Ясно"
    elif code in [1, 2, 3]:
        return "⛅ Облачно"
    elif code in [45, 48]:
        return "🌫 Туман"
    elif code in [51, 53, 55]:
        return "🌦 Морось"
    elif code in [61, 63, 65]:
        return "🌧 Дождь"
    elif code in [71, 73, 75]:
        return "❄️ Снег"
    elif code in [80, 81, 82]:
        return "🌧 Ливень"
    elif code in [95, 96, 99]:
        return "⛈ Гроза"
    else:
        return "🌡 Неизвестно"


def check_rain():
    global notified
    try:
        data   = get_rain_forecast()
        hours  = data["hourly"]["time"]
        prob   = data["hourly"]["precipitation_probability"]
        precip = data["hourly"]["precipitation"]

        now = datetime.now()
        rain_soon = False
        rain_info = {}

        for i, t in enumerate(hours):
            hour_dt  = datetime.fromisoformat(t)
            diff_min = (hour_dt - now).total_seconds() / 60
            if 0 < diff_min <= 120 and prob[i] >= THRESHOLD:
                rain_soon = True
                rain_info = {
                    "time": t[11:16],
                    "prob": prob[i],
                    "mm":   precip[i],
                }
                break

        if rain_soon and not notified:
            msg = (
                f"🌧 Ожидается дождь в {CITY_NAME}!\n\n"
                f"⏰ Время: ~{rain_info['time']}\n"
                f"📊 Вероятность: {rain_info['prob']}%\n"
                f"💧 Осадки: {rain_info['mm']} мм\n\n"
                f"☂️ Возьми зонт!"
            )
            send_message(OWNER_ID, msg)
            notified = True
            print(f"[{datetime.now().strftime('%H:%M')}] Уведомление отправлено!")

        elif not rain_soon:
            if notified:
                print(f"[{datetime.now().strftime('%H:%M')}] Дождя нет, флаг сброшен")
            notified = False

        print(f"[{datetime.now().strftime('%H:%M')}] Проверка выполнена. Дождь: {rain_soon}")

    except Exception as e:
        print(f"Ошибка проверки погоды: {e}")


def handle_commands():
    offset = None
    while True:
        try:
            updates = get_updates(offset)
            for update in updates.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message", {})
                text = msg.get("text", "")
                chat_id = msg.get("chat", {}).get("id")

                if not chat_id:
                    continue

                if text == "/start":
                    send_message(
                        chat_id,
                        f"✅ Привет! Я погодный бот!\n"
                        f"📍 Город: {CITY_NAME}\n\n"
                        f"Команды:\n"
                        f"/weather — текущая погода\n"
                        f"/check — проверить дождь сейчас\n"
                        f"/status — ожидается ли дождь"
                    )
                elif text == "/weather":
                    try:
                        data = get_current_weather()
                        c = data["current"]
                        code = c["weather_code"]
                        reply = (
                            f"{weather_code_to_emoji(code)}\n\n"
                            f"📍 {CITY_NAME}\n"
                            f"🌡 Температура: {c['temperature_2m']}°C\n"
                            f"🤔 Ощущается как: {c['apparent_temperature']}°C\n"
                            f"💧 Влажность: {c['relative_humidity_2m']}%\n"
                            f"💨 Ветер: {c['wind_speed_10m']} км/ч\n"
                            f"🌧 Осадки: {c['precipitation']} мм\n"
                        )
                        send_message(chat_id, reply)
                    except Exception as e:
                        send_message(chat_id, f"Ошибка получения погоды: {e}")

                elif text == "/check":
                    send_message(chat_id, "🔍 Проверяю прогноз...")
                    check_rain()
                elif text == "/status":
                    s = "🔴 Дождь ожидается" if notified else "🟢 Дождя не ожидается"
                    send_message(chat_id, f"{s}\n📍 {CITY_NAME}\n📊 Порог: {THRESHOLD}%")

        except Exception as e:
            print(f"Ошибка команд: {e}")
            time.sleep(5)


def run_schedule():
    schedule.every(20).minutes.do(check_rain)
    check_rain()
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    print("Бот запущен! Нажми Ctrl+C чтобы остановить.")
    print(f"Город: {CITY_NAME} | Порог: {THRESHOLD}%")
    threading.Thread(target=run_schedule, daemon=True).start()
    handle_commands()
