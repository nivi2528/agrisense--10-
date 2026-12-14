"""
Reference data for the 5 soil types used across the app.

organic_carbon_pct : typical topsoil organic carbon content (%) — drives
                      the carbon-sequestration correction in carbon_analysis.py
fertility_multiplier: relative fertilizer input a farmer typically needs on
                       this soil to hit the same yield (1.0 = baseline)
water_retention     : 0-1, higher = holds water longer = less irrigation needed
"""

SOIL_TYPES = {
    "Black Soil": {
        "organic_carbon_pct": 0.9,
        "fertility_multiplier": 0.85,
        "water_retention": 0.80,
        "description": "High clay content, excellent moisture retention, "
                        "naturally fertile (regur soil). Common under cotton, "
                        "soybean, wheat.",
    },
    "Red Soil": {
        "organic_carbon_pct": 0.45,
        "fertility_multiplier": 1.15,
        "water_retention": 0.45,
        "description": "Iron-oxide rich, low natural fertility, drains fast. "
                        "Needs more fertilizer and irrigation to compensate.",
    },
    "Loamy Soil": {
        "organic_carbon_pct": 0.70,
        "fertility_multiplier": 1.0,
        "water_retention": 0.65,
        "description": "Balanced sand/silt/clay mix — the agronomic baseline. "
                        "Good drainage and fertility.",
    },
    "Alluvial Soil": {
        "organic_carbon_pct": 0.60,
        "fertility_multiplier": 0.95,
        "water_retention": 0.60,
        "description": "River-deposited, fertile, common in the Indo-Gangetic "
                        "plain. Good for most cereal crops.",
    },
    "Chalky Soil": {
        "organic_carbon_pct": 0.25,
        "fertility_multiplier": 1.30,
        "water_retention": 0.35,
        "description": "Alkaline, stony, low organic matter, drains very "
                        "fast — highest input requirement of the five.",
    },
}

SOIL_NAMES = list(SOIL_TYPES.keys())


def get_soil(name: str) -> dict:
    if name not in SOIL_TYPES:
        raise ValueError(f"Unknown soil type: {name}. Options: {SOIL_NAMES}")
    return SOIL_TYPES[name]
