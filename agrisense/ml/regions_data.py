"""Legacy module (not wired into the current dashboard). Rough regional
climate presets, used by decision_engine.py for the old crop-recommendation
flow's default rainfall/temperature/humidity when a user just picks a region
name instead of typing exact numbers."""

REGIONS = {
    "Indo-Gangetic Plain": {"rainfall_mm": 900, "temperature_c": 27, "humidity_pct": 65},
    "Deccan Plateau":      {"rainfall_mm": 750, "temperature_c": 29, "humidity_pct": 55},
    "Western Ghats":       {"rainfall_mm": 2200, "temperature_c": 24, "humidity_pct": 80},
    "Thar Desert Fringe":  {"rainfall_mm": 300, "temperature_c": 34, "humidity_pct": 30},
    "Coastal Tamil Nadu":  {"rainfall_mm": 1100, "temperature_c": 30, "humidity_pct": 75},
}
