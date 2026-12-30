"""Names, colours and paths used everywhere in the app."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

CITIES = ["Delhi", "Kolkata", "Mumbai", "Chennai", "Bengaluru"]
STATIONS = {"Delhi": "Anand Vihar", "Kolkata": "Victoria", "Mumbai": "Colaba", "Chennai": "Velachery", "Bengaluru": "Silk Board"}
# One fixed colour per city in every chart (same as the notebooks).
CITY_COLOR = dict(zip(CITIES, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]))

# CPCB's official AQI categories and colours.
AQI_CATS = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
AQI_COLOR = ["#00a651", "#a3c853", "#fff200", "#f99d1c", "#ed1c24", "#a5232a"]
AQI_EDGES = [0, 50, 100, 200, 300, 400, float("inf")]

BLUE, GREY, RED = "#257de0", "#a9b1bb", "#ec4647"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Summer", 4: "Summer", 5: "Summer", 6: "Monsoon", 7: "Monsoon",
          8: "Monsoon", 9: "Monsoon", 10: "Post-monsoon", 11: "Post-monsoon"}
SEASONS = ["Winter", "Summer", "Monsoon", "Post-monsoon"]
NICE = {"pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2", "co": "CO", "o3": "Ozone", "nh3": "NH3",
        "temp": "Temperature", "rh": "Humidity", "ws": "Wind speed", "co_8h": "CO (8-hour max)", "o3_8h": "Ozone (8-hour max)", "aqi": "AQI"}
SAFE_PM25 = 60      # India's 24-hour limit, µg/m³
POOR_AQI = 200      # "Poor or worse" means AQI above this
