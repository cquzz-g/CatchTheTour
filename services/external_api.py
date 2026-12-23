import requests

CBR_URL = "https://cbr-xml-daily.ru"
WEATHER_URL = "https://open-meteo.com"

FALLBACK_RATES = {"USD": 92.50, "EUR": 99.80, "is_live": False}

RESORT_COORDS = {
    "Абхазия": ("Гагра", 43.28, 40.26, "+18 °C, солнечно"),
    "Осетия": ("Владикавказ", 43.02, 44.68, "+14 °C, переменная облачность"),
    "Вьетнам": ("Нячанг", 12.24, 109.19, "+29 °C, ясно"),
    "Турция": ("Анталья", 36.89, 30.71, "+22 °C, солнечно"),
    "ОАЭ": ("Дубай", 25.20, 55.27, "+31 °C, ясно"),
    "Италия": ("Рим", 41.90, 12.50, "+19 °C, малооблачно"),
}

WEATHER_LABELS = {
    0: "ясно",
    1: "преимущественно ясно",
    2: "переменная облачность",
    3: "пасмурно",
    45: "туман",
    48: "изморозь",
    51: "лёгкая морось",
    53: "морось",
    55: "сильная морось",
    61: "небольшой дождь",
    63: "дождь",
    65: "сильный дождь",
    71: "небольшой снег",
    73: "снег",
    75: "сильный снег",
    80: "кратковременный дождь",
    81: "ливень",
    95: "гроза",
}

def get_currency_rates():
    """Возвращает курсы USD и EUR к рублю (живые с ЦБ РФ или резервные)."""
    try:
        response = requests.get(CBR_URL, timeout=4)
        response.raise_for_status()
        valutes = response.json().get("Valute", {})
        usd = valutes["USD"]["Value"] / valutes["USD"]["Nominal"]
        eur = valutes["EUR"]["Value"] / valutes["EUR"]["Nominal"]
        return {"USD": usd, "EUR": eur, "is_live": True}
    except Exception:
        return FALLBACK_RATES

def format_price_in_currencies(rub_amount, rates):
    """Форматирует цену тура в рублях, долларах и евро."""
    base = f"{rub_amount:,} ₽".replace(",", " ")
    if not rates:
        return base
    usd_val = rub_amount / rates["USD"]
    eur_val = rub_amount / rates["EUR"]
    return f"{base} (~{usd_val:.0f} $ / ~{eur_val:.0f} €)"

def get_resort_weather(country):
    """Возвращает строку с погодой на основном курорте направления."""
    resort = RESORT_COORDS.get(country)
    if not resort:
        return None

    city, lat, lon, fallback_weather = resort
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,wind_speed_10m,weather_code",
        "timezone": "auto",
    }
    try:
        response = requests.get(WEATHER_URL, params=params, timeout=4)
        response.raise_for_status()
        current = response.json().get("current")
        if not current:
            return f"{city}: {fallback_weather}"
        temp = current["temperature_2m"]
        wind = current["wind_speed_10m"]
        code = int(current.get("weather_code", -1))
        desc = WEATHER_LABELS.get(code, "переменная погода")
        return f"{city}: {temp:+.1f} °C, {desc}, ветер {wind} км/ч"
    except Exception:
        return f"{city}: {fallback_weather}"
