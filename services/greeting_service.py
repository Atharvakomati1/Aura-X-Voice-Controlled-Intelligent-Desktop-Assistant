from datetime import datetime
import os

from dotenv import load_dotenv
import requests

load_dotenv()


def get_greeting():
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    elif hour < 18:
        return "Good afternoon"
    return "Good evening"


def number_to_words(n):
    words = {
        1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
        6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
        11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth",
        15: "fifteenth", 16: "sixteenth", 17: "seventeenth",
        18: "eighteenth", 19: "nineteenth", 20: "twentieth",
        21: "twenty-first", 22: "twenty-second", 23: "twenty-third",
        24: "twenty-fourth", 25: "twenty-fifth", 26: "twenty-sixth",
        27: "twenty-seventh", 28: "twenty-eighth", 29: "twenty-ninth",
        30: "thirtieth", 31: "thirty-first",
    }
    return words.get(n, str(n))


def get_date():
    now = datetime.now()
    day = now.strftime("%A")
    date_word = number_to_words(now.day)
    month = now.strftime("%B")
    return f"{day}, the {date_word} of {month}"


def get_weather():
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        return "Weather is currently unavailable"

    try:
        # Note: ip-api.com free tier uses HTTP (HTTPS requires a paid key)
        loc_resp = requests.get("http://ip-api.com/json/", timeout=5)
        loc_resp.raise_for_status()
        city = loc_resp.json().get("city")
        if not city:
            return "Weather is currently unavailable"

        weather_resp = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": api_key, "units": "metric"},
            timeout=5,
        )
        weather_resp.raise_for_status()
        data = weather_resp.json()

        desc = data["weather"][0]["description"].lower()
        temp = int(round(data["main"]["temp"]))
        return f"The weather is {desc} today with a temperature around {temp}°C"
    except Exception:
        return "Weather is currently unavailable"


def generate_intro():
    greeting = get_greeting()
    date = get_date()
    weather = get_weather()
    return f"{greeting}, Sir. Today is {date}. {weather}. How may I assist you?"
