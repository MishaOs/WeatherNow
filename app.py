
from flask import Flask, request, render_template_string
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import URLError, HTTPError
from datetime import datetime
import json
import time

app = Flask(__name__)

# ==========================================
# НАЛАШТУВАННЯ ПОГОДИ
# ==========================================

WEATHER_CODES = {
    0: ("Ясно", "☀️"),
    1: ("Переважно ясно", "🌤️"),
    2: ("Мінлива хмарність", "⛅"),
    3: ("Хмарно", "☁️"),
    45: ("Туман", "🌫️"),
    48: ("Паморозь", "🌫️"),
    51: ("Легка мряка", "🌦️"),
    53: ("Мряка", "🌦️"),
    55: ("Сильна мряка", "🌧️"),
    61: ("Невеликий дощ", "🌧️"),
    63: ("Дощ", "🌧️"),
    65: ("Сильний дощ", "🌧️"),
    71: ("Невеликий сніг", "🌨️"),
    73: ("Сніг", "❄️"),
    75: ("Сильний сніг", "❄️"),
    77: ("Снігова крупа", "🌨️"),
    80: ("Злива", "🌧️"),
    81: ("Сильна злива", "🌧️"),
    82: ("Дуже сильна злива", "⛈️"),
    85: ("Снігопад", "🌨️"),
    86: ("Сильний снігопад", "❄️"),
    95: ("Гроза", "⛈️"),
    96: ("Гроза з градом", "⛈️"),
    99: ("Сильна гроза з градом", "⛈️")
}


# ==========================================
# ОТРИМАННЯ ДАНИХ З ІНТЕРНЕТУ
# ==========================================


API_CACHE = {}

def get_json(url, params):
    full_url = url + "?" + urlencode(params)

    # Проверяем, есть ли сохранённые данные
    cached = API_CACHE.get(full_url)

    if cached and time.time() - cached["time"] < 600:
        return cached["data"]

    # Если данных нет, обращаемся к API
    try:
        with urlopen(full_url, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

        API_CACHE[full_url] = {
            "data": data,
            "time": time.time()
        }

        return data

   except HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    print("ОШИБКА HTTP:", e.code, body, flush=True)
    raise

except Exception as e:
    print("ОШИБКА ЗАПРОСА:", full_url, repr(e), flush=True)
    raise



def get_weather(city):

    # Пошук міста
    geo_data = get_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {
            "name": city,
            "count": 1,
            "language": "uk",
            "format": "json"
        }
    )

    results = geo_data.get("results", [])

    if not results:
        return None, "Місто не знайдено. Перевірте назву."

    place = results[0]

    latitude = place["latitude"]
    longitude = place["longitude"]

    city_name = place["name"]
    country = place.get("country", "")

    # Отримання погоди
    weather_data = get_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": latitude,
            "longitude": longitude,

            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "is_day,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m,"
                "wind_direction_10m,"
                "pressure_msl"
            ),

            "daily": (
    "weather_code,"
    "temperature_2m_max,"
    "temperature_2m_min,"
    "precipitation_probability_max"
),

            "forecast_days": 5,
            "timezone": "auto"
        }
    )

    current = weather_data["current"]
    daily = weather_data["daily"]

    code = current["weather_code"]

    description, emoji = WEATHER_CODES.get(
        code, ("Невідома погода", "🌡️")
    )

    # Прогноз на 5 днів
    forecast = []

    weekdays = [
        "Понеділок",
        "Вівторок",
        "Середа",
        "Четвер",
        "П'ятниця",
        "Субота",
        "Неділя"
    ]

    for i, day in enumerate(daily["time"]):

        day_date = datetime.strptime(day, "%Y-%m-%d")

        day_code = daily["weather_code"][i]

        day_description, day_emoji = WEATHER_CODES.get(
            day_code, ("Мінлива погода", "🌤️")
        )

        forecast.append({
            "date": day_date.strftime("%d.%m"),
            "weekday": weekdays[day_date.weekday()],
            "emoji": day_emoji,
            "description": day_description,
            "max": round(daily["temperature_2m_max"][i]),
            "min": round(daily["temperature_2m_min"][i]),
            "rain": daily["precipitation_probability_max"][i]
        })

    return {
        "city": city_name,
        "country": country,
        "temperature": round(current["temperature_2m"]),
        "feels_like": round(current["apparent_temperature"]),
        "humidity": current["relative_humidity_2m"],
        "wind": current["wind_speed_10m"],
        "wind_direction": current["wind_direction_10m"],
        "pressure": round(current["pressure_msl"]),
        "precipitation": current["precipitation"],
        "description": description,
        "emoji": emoji,
        "forecast": forecast,
        "updated": current["time"].replace("T", " ")
    }, None


# ==========================================
# ДИЗАЙН САЙТУ
# ==========================================

HTML = """
<!DOCTYPE html>
<html lang="uk">

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<title>WeatherNow — Погода онлайн</title>

<style>

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: Arial, sans-serif;
    background: linear-gradient(135deg, #101b35, #183e68);
    color: white;
    min-height: 100vh;
    padding: 30px 15px;
}

.container {
    max-width: 1000px;
    margin: auto;
}

header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 35px;
    gap: 15px;
}

.logo {
    font-size: 30px;
    font-weight: bold;
}

.logo span {
    color: #62c7ff;
}

.tagline {
    color: #a9c5e3;
    font-size: 14px;
    margin-top: 7px;
}

.header-label {
    color: #a9c5e3;
    font-size: 13px;
    letter-spacing: 2px;
}

.search {
    display: flex;
    gap: 12px;
    margin-bottom: 30px;
}

input {
    flex: 1;
    min-width: 0;
    padding: 16px;
    border: 1px solid #41658a;
    border-radius: 14px;
    background: #203c5d;
    color: white;
    font-size: 16px;
    outline: none;
}

input::placeholder {
    color: #a9bfd7;
}

button {
    padding: 15px 25px;
    border: none;
    border-radius: 14px;
    background: #40aaf0;
    color: white;
    font-size: 15px;
    font-weight: bold;
    cursor: pointer;
    transition: 0.2s;
}

button:hover {
    background: #258bd0;
    transform: translateY(-2px);
}

.weather-card {
    background: linear-gradient(135deg, #287bb6, #234b85);
    padding: 35px;
    border-radius: 25px;
    box-shadow: 0 15px 40px #0004;
    margin-bottom: 30px;
}

.city {
    font-size: 30px;
    font-weight: bold;
}

.country {
    color: #d0e7fa;
    margin-top: 7px;
}

.main-weather {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: 35px 0;
    gap: 20px;
}

.temperature {
    font-size: 85px;
    font-weight: bold;
}

.weather-icon {
    font-size: 100px;
}

.description {
    font-size: 22px;
    color: #e3f3ff;
}

.feels {
    margin-top: 12px;
    color: #c7e2fa;
    font-size: 15px;
}

.details {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-top: 25px;
}

.detail {
    background: #ffffff19;
    padding: 20px 14px;
    border-radius: 16px;
    transition: 0.2s;
}

.detail:hover {
    background: #ffffff2b;
    transform: translateY(-3px);
}

.detail-label {
    color: #c5def3;
    font-size: 13px;
    margin-bottom: 12px;
}

.detail-value {
    font-size: 20px;
    font-weight: bold;
}

.section-title {
    font-size: 25px;
    margin: 35px 0 20px;
}

.forecast {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 13px;
}

.day {
    background: #203c5d;
    padding: 20px 10px;
    border-radius: 17px;
    text-align: center;
    transition: 0.2s;
}

.day:hover {
    background: #2c5279;
    transform: translateY(-4px);
}

.day-name {
    font-weight: bold;
    font-size: 13px;
}

.day-date {
    color: #a8c5e0;
    font-size: 12px;
    margin-top: 6px;
}

.day-icon {
    font-size: 38px;
    margin: 17px 0;
}

.day-description {
    font-size: 12px;
    color: #d1e4f7;
    min-height: 30px;
}

.day-temp {
    margin-top: 12px;
    font-weight: bold;
}

.day-rain {
    font-size: 12px;
    color: #9dd9ff;
    margin-top: 12px;
}

.error {
    background: #873e4c;
    padding: 17px;
    border-radius: 13px;
    margin-bottom: 20px;
}

.update {
    color: #a8c5e0;
    margin-top: 22px;
    font-size: 12px;
}

footer {
    text-align: center;
    margin-top: 45px;
    color: #91abc5;
    font-size: 13px;
    line-height: 2;
}

@media (max-width: 700px) {

    header {
        flex-direction: column;
        align-items: flex-start;
    }

    .details {
        grid-template-columns: repeat(2, 1fr);
    }

    .forecast {
        grid-template-columns: repeat(2, 1fr);
    }

    .temperature {
        font-size: 60px;
    }

    .weather-icon {
        font-size: 70px;
    }

    .weather-card {
        padding: 23px;
    }

}

@media (max-width: 400px) {

    .search {
        flex-direction: column;
    }

}

</style>

</head>

<body>

<div class="container">

<header>

    <div>
        <div class="logo">🌤️ Weather<span>Now</span></div>

        <div class="tagline">
            Погода у твоєму місті
        </div>
    </div>

    <div class="header-label">
        ПОГОДА ОНЛАЙН
    </div>

</header>


<form class="search" action="/" method="GET">

    <input
        type="text"
        name="city"
        placeholder="Введіть назву міста..."
        value="{{ city }}"
        required
    >

    <button type="submit">
        🔍 Знайти
    </button>

</form>


{% if error %}

    <div class="error">
        {{ error }}
    </div>

{% endif %}


{% if weather %}

<div class="weather-card">

    <div class="city">
        📍 {{ weather.city }}
    </div>

    <div class="country">
        {{ weather.country }}
    </div>


    <div class="main-weather">

        <div>

            <div class="temperature">
                {{ weather.temperature }}°C
            </div>

            <div class="description">
                {{ weather.description }}
            </div>

            <div class="feels">
                Відчувається як {{ weather.feels_like }}°C
            </div>

        </div>

        <div class="weather-icon">
            {{ weather.emoji }}
        </div>

    </div>


    <div class="details">

        <div class="detail">

            <div class="detail-label">
                💧 Вологість
            </div>

            <div class="detail-value">
                {{ weather.humidity }}%
            </div>

        </div>


        <div class="detail">

            <div class="detail-label">
                💨 Вітер
            </div>

            <div class="detail-value">
                {{ weather.wind }} км/год
            </div>

        </div>


        <div class="detail">

            <div class="detail-label">
                🌡️ Тиск
            </div>

            <div class="detail-value">
                {{ weather.pressure }} гПа
            </div>

        </div>


        <div class="detail">

            <div class="detail-label">
                🌧️ Опади
            </div>

            <div class="detail-value">
                {{ weather.precipitation }} мм
            </div>

        </div>

    </div>

</div>


<h2 class="section-title">
    📅 Прогноз на 5 днів
</h2>


<div class="forecast">

{% for day in weather.forecast %}

    <div class="day">

        <div class="day-name">
            {{ day.weekday }}
        </div>

        <div class="day-date">
            {{ day.date }}
        </div>

        <div class="day-icon">
            {{ day.emoji }}
        </div>

        <div class="day-description">
            {{ day.description }}
        </div>

        <div class="day-temp">
            {{ day.max }}° / {{ day.min }}°
        </div>

        <div class="day-rain">
            ☔ {{ day.rain }}% опадів
        </div>

    </div>

{% endfor %}

</div>


<div class="update">
    Останнє оновлення: {{ weather.updated }}
</div>

{% endif %}


<footer>

    <div>WeatherNow © 2026</div>

    <div>Дані про погоду: Open-Meteo</div>

    <div>Створено на Python та Flask 🇺🇦</div>

</footer>

</div>

</body>
</html>
"""


# ==========================================
# ГОЛОВНА СТОРІНКА
# ==========================================


@app.route("/")
def home():

    if request.method == "HEAD":
        return "", 200

    city = request.args.get("city", "Київ").strip()

    if not city:
        city = "Київ"

    weather = None
    error = None

    try:
        weather, error = get_weather(city)

    except URLError as e:
        print("ПОМИЛКА ПОГОДНОГО API:", repr(e), flush=True)
        error = "Немає з'єднання з погодним сервісом. Перевірте інтернет."

    except TimeoutError as e:
        print("ЧАС ОЧІКУВАННЯ ВИЧЕРПАНО:", repr(e), flush=True)
        error = "Час очікування відповіді від погодного сервісу вичерпано."

    except (KeyError, ValueError, IndexError) as e:
        print("ПОМИЛКА ДАНИХ:", repr(e), flush=True)
        error = "Не вдалося отримати дані про погоду. Спробуйте ще раз."

    except Exception as e:
        print("ІНША ПОМИЛКА:", repr(e), flush=True)
        error = "Сталася помилка. Спробуйте пізніше."

    return render_template_string(
        HTML,
        weather=weather,
        city=city,
        error=error
    )



# ==========================================
# ЗАПУСК САЙТУ
# ==========================================

if __name__ == "__main__":

    print("================================")
    print("WeatherNow успішно запущено!")
    print("Відкрийте: http://127.0.0.1:5000")
    print("================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
