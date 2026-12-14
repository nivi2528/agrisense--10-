"""
Per-crop baseline input requirements, used by the IPCC-style rule engine.

Values are representative agronomic averages per hectare per season
(Tier-1 style), NOT lab measurements of any specific field. This is stated
explicitly in the report / viva — see README section 9.

fertilizer_kg_n_ha : kg of nitrogen fertilizer per hectare (main driver of
                      N2O emissions)
irrigation_mm      : typical seasonal irrigation water depth in mm
machinery_hours_ha : diesel machinery hours per hectare (tillage, harvest)
base_yield_t_ha    : typical yield, used only for illustrative reporting
"""

CROP_PROFILES = {
    "rice":        {"fertilizer_kg_n_ha": 120, "irrigation_mm": 1200, "machinery_hours_ha": 18, "base_yield_t_ha": 4.0},
    "wheat":       {"fertilizer_kg_n_ha": 110, "irrigation_mm": 450,  "machinery_hours_ha": 14, "base_yield_t_ha": 3.2},
    "maize":       {"fertilizer_kg_n_ha": 150, "irrigation_mm": 500,  "machinery_hours_ha": 15, "base_yield_t_ha": 5.5},
    "cotton":      {"fertilizer_kg_n_ha": 100, "irrigation_mm": 700,  "machinery_hours_ha": 12, "base_yield_t_ha": 1.8},
    "soybean":     {"fertilizer_kg_n_ha": 25,  "irrigation_mm": 450,  "machinery_hours_ha": 10, "base_yield_t_ha": 2.5},
    "sugarcane":   {"fertilizer_kg_n_ha": 200, "irrigation_mm": 1800, "machinery_hours_ha": 22, "base_yield_t_ha": 70.0},
    "groundnut":   {"fertilizer_kg_n_ha": 20,  "irrigation_mm": 400,  "machinery_hours_ha": 9,  "base_yield_t_ha": 1.9},
    "millet":      {"fertilizer_kg_n_ha": 40,  "irrigation_mm": 250,  "machinery_hours_ha": 8,  "base_yield_t_ha": 1.3},
    "sorghum":     {"fertilizer_kg_n_ha": 60,  "irrigation_mm": 350,  "machinery_hours_ha": 9,  "base_yield_t_ha": 1.8},
    "barley":      {"fertilizer_kg_n_ha": 90,  "irrigation_mm": 350,  "machinery_hours_ha": 12, "base_yield_t_ha": 2.8},
    "chickpea":    {"fertilizer_kg_n_ha": 15,  "irrigation_mm": 300,  "machinery_hours_ha": 9,  "base_yield_t_ha": 1.4},
    "lentil":      {"fertilizer_kg_n_ha": 15,  "irrigation_mm": 250,  "machinery_hours_ha": 8,  "base_yield_t_ha": 1.1},
    "mustard":     {"fertilizer_kg_n_ha": 60,  "irrigation_mm": 300,  "machinery_hours_ha": 9,  "base_yield_t_ha": 1.3},
    "sunflower":   {"fertilizer_kg_n_ha": 55,  "irrigation_mm": 400,  "machinery_hours_ha": 10, "base_yield_t_ha": 1.6},
    "potato":      {"fertilizer_kg_n_ha": 140, "irrigation_mm": 500,  "machinery_hours_ha": 16, "base_yield_t_ha": 22.0},
    "tomato":      {"fertilizer_kg_n_ha": 130, "irrigation_mm": 550,  "machinery_hours_ha": 14, "base_yield_t_ha": 25.0},
    "onion":       {"fertilizer_kg_n_ha": 100, "irrigation_mm": 450,  "machinery_hours_ha": 13, "base_yield_t_ha": 18.0},
    "banana":      {"fertilizer_kg_n_ha": 200, "irrigation_mm": 1600, "machinery_hours_ha": 10, "base_yield_t_ha": 35.0},
    "sugar_beet":  {"fertilizer_kg_n_ha": 120, "irrigation_mm": 500,  "machinery_hours_ha": 15, "base_yield_t_ha": 55.0},
    "jute":        {"fertilizer_kg_n_ha": 50,  "irrigation_mm": 700,  "machinery_hours_ha": 10, "base_yield_t_ha": 2.2},
    "tobacco":     {"fertilizer_kg_n_ha": 80,  "irrigation_mm": 450,  "machinery_hours_ha": 11, "base_yield_t_ha": 1.7},
    "tea":         {"fertilizer_kg_n_ha": 90,  "irrigation_mm": 1400, "machinery_hours_ha": 8,  "base_yield_t_ha": 2.0},
}

CROP_NAMES = list(CROP_PROFILES.keys())


def get_crop(name: str) -> dict:
    key = name.strip().lower()
    if key not in CROP_PROFILES:
        raise ValueError(f"Unknown crop: {name}. Options: {CROP_NAMES}")
    return CROP_PROFILES[key]
