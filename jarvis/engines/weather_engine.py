"""
JARVIS Real-Time Weather Engine:
Fetches live ground-truth weather data with zero external API keys needed.
"""
import urllib.request
import urllib.parse
import json

class WeatherEngine:
    def get_weather(self, location: str = "") -> dict:
        location_clean = location.strip().strip("'\"?.,! ")
        # If user passed filler words like 'today', 'current', 'outside', clear it for auto-IP detection
        if location_clean.lower() in ("today", "current", "outside", "now", "my location", "here", "weather"):
            location_clean = ""

        # Remove "weather in", "weather of", "weather" from location if present
        if location_clean:
            import re
            location_clean = re.sub(r'^(?:what\s+is\s+the\s+)?(?:current\s+)?weather\s+(?:in|of|for|at)?\s*', '', location_clean, flags=re.I).strip()
            location_clean = re.sub(r'\s+weather$', '', location_clean, flags=re.I).strip()

        loc_encoded = urllib.parse.quote(location_clean) if location_clean else ""
        url = f"https://wttr.in/{loc_encoded}?format=j1" if loc_encoded else "https://wttr.in/?format=j1"

        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'curl/7.68.0'})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                current = data['current_condition'][0]
                temp_c = current['temp_C']
                desc = current['weatherDesc'][0]['value']
                humidity = current['humidity']
                feels_like = current['FeelsLikeC']
                wind = current['windspeedKmph']

                area = location_clean
                if not area:
                    try:
                        area = data['nearest_area'][0]['areaName'][0]['value']
                    except Exception:
                        area = "your current location"

                summary = (
                    f"In {area.capitalize()}, it is currently {desc.lower()} with a temperature of "
                    f"{temp_c}°C (feels like {feels_like}°C), {humidity}% humidity, and winds at {wind} km/h."
                )
                return {
                    "success": True,
                    "location": area,
                    "temperature": temp_c,
                    "condition": desc,
                    "feels_like": feels_like,
                    "humidity": humidity,
                    "wind_kmph": wind,
                    "summary": summary
                }
        except Exception as e:
            # Fallback to plain format
            try:
                plain_url = f"https://wttr.in/{loc_encoded}?format=%l:+%C+%t,+humidity+%h" if loc_encoded else "https://wttr.in/?format=%l:+%C+%t,+humidity+%h"
                req = urllib.request.Request(plain_url, headers={'User-Agent': 'curl/7.68.0'})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    text = resp.read().decode('utf-8').strip()
                    if text and not text.startswith("<"):
                        return {"success": True, "summary": f"Current weather: {text}."}
            except Exception:
                pass
            return {"success": False, "summary": f"Could not retrieve real-time weather data: {e}"}

weather_engine = WeatherEngine()
