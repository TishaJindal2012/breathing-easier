"""Names, colours and paths used everywhere in the app."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

CITIES = ["Delhi", "Kolkata", "Mumbai", "Chennai", "Bengaluru"]
STATIONS = {"Delhi": "Anand Vihar", "Kolkata": "Victoria", "Mumbai": "Colaba", "Chennai": "Velachery", "Bengaluru": "Silk Board"}

# The colour rule of the whole site: green to red always means how harmful the air is (or whether a target was met).
# Blue and grey are for everything else, such as our model against the simple guess.
# Categories and limits are CPCB's official ones. The shades are a little deeper than CPCB's, so they can be read on white and on dark.
AQI_CATS = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
AQI_COLOR = ["#1f9d55", "#7fb539", "#e3b008", "#f07a13", "#e02b2f", "#a81e3c"]
AQI_INK = ["#07130c"] * 4 + ["#ffffff"] * 2                       # text colour that is readable on each shade
AQI_EDGES = [0, 50, 100, 200, 300, 400, float("inf")]
PM25_EDGES = [0, 30, 60, 90, 120, 250, float("inf")]             # the same six categories for a day's average PM2.5, µg/m³
GOOD, WARN, BAD = 0, 3, 4                                         # green, orange, red

BLUE, GREY, RED = "#257de0", "#a9b1bb", "#ec4647"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Summer", 4: "Summer", 5: "Summer", 6: "Monsoon", 7: "Monsoon",
          8: "Monsoon", 9: "Monsoon", 10: "Post-monsoon", 11: "Post-monsoon"}
SEASONS = ["Winter", "Summer", "Monsoon", "Post-monsoon"]
NICE = {"pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2", "co": "CO", "o3": "Ozone", "nh3": "NH3",
        "temp": "Temperature", "rh": "Humidity", "ws": "Wind speed", "co_8h": "CO (8-hour max)", "o3_8h": "Ozone (8-hour max)", "aqi": "AQI"}
SAFE_PM25 = 60      # India's 24-hour limit, µg/m³
POOR_AQI = 200      # "Poor or worse" means AQI above this


def band(value, edges=PM25_EDGES):
    """Which of the six categories a value falls in: 0 is Good, 5 is Severe. None if the value is missing."""
    if value is None or value != value:
        return None
    return next(i for i, top in enumerate(edges[1:]) if value <= top)
