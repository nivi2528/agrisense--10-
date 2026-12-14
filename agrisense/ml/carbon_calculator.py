"""
Rule-based CO2e engine (IPCC Tier-1 style emission factors).

This is intentionally transparent and auditable — every number here is a
published-style emission factor, not a black box. The DL correction layer
(train_carbon_correction.py / carbon_analysis.py) sits ON TOP of this to
account for soil-specific carbon sequestration that a flat rule engine
can't capture.

Emission factors (representative, Tier-1 style — see README section 9):
  - N fertilizer:      5.5 kg CO2e per kg of N applied (production + N2O)
  - Irrigation:        0.15 kg CO2e per mm per hectare (diesel pump) or
                        0.03 kg CO2e per mm per hectare (electric/canal)
  - Machinery diesel:  2.68 kg CO2e per liter; ~4.5 L/hour average tractor use
  - Carbon credit price: $8 / ton CO2e (illustrative voluntary-market rate)
"""

from ml.crop_profiles import get_crop
from ml.soil_types import get_soil

N_FERTILIZER_FACTOR = 5.5          # kg CO2e / kg N
MACHINERY_DIESEL_L_PER_HOUR = 4.5
DIESEL_FACTOR = 2.68               # kg CO2e / liter
CARBON_CREDIT_USD_PER_TON = 8.0

IRRIGATION_FACTORS = {
    "diesel": 0.15,     # kg CO2e / mm / ha
    "electric": 0.05,
    "canal": 0.03,
    "rainfed": 0.0,
}


def temperature_water_multiplier(temperature_c: float) -> float:
    """Hotter days -> more evapotranspiration -> more irrigation needed.
    Baseline at 25C; scales +2%/degree above, -1%/degree below, clamped."""
    delta = temperature_c - 25.0
    if delta >= 0:
        mult = 1.0 + 0.02 * delta
    else:
        mult = 1.0 + 0.01 * delta
    return max(0.5, min(mult, 1.8))


def compute_footprint(crop: str, soil_type: str, temperature_c: float,
                       area_ha: float = 1.0, irrigation_type: str = "diesel",
                       tillage: str = "conventional", organic_pct: float = 0.0) -> dict:
    """
    Returns the raw (pre-DL-correction) CO2e footprint broken down by source.
    All outputs are for the given area_ha (default 1 ha).
    """
    crop_p = get_crop(crop)
    soil_p = get_soil(soil_type)

    fert_multiplier = soil_p["fertility_multiplier"]
    water_mult_temp = temperature_water_multiplier(temperature_c)
    water_mult_soil = 1.0 + (0.5 - soil_p["water_retention"])  # drier soil needs more water
    organic_reduction = 1.0 - min(organic_pct, 0.3)  # organic farming cuts synthetic fert use

    # Fertilizer emissions
    n_applied = crop_p["fertilizer_kg_n_ha"] * fert_multiplier * organic_reduction * area_ha
    fert_co2e = n_applied * N_FERTILIZER_FACTOR

    # Irrigation emissions
    irrigation_mm = crop_p["irrigation_mm"] * water_mult_temp * water_mult_soil
    irr_factor = IRRIGATION_FACTORS.get(irrigation_type, IRRIGATION_FACTORS["diesel"])
    irr_co2e = irrigation_mm * irr_factor * area_ha

    # Machinery emissions
    tillage_mult = {"conventional": 1.0, "reduced": 0.7, "no_till": 0.4}.get(tillage, 1.0)
    machinery_hours = crop_p["machinery_hours_ha"] * tillage_mult * area_ha
    machinery_co2e = machinery_hours * MACHINERY_DIESEL_L_PER_HOUR * DIESEL_FACTOR

    total = fert_co2e + irr_co2e + machinery_co2e

    return {
        "fertilizer_co2e_kg": round(fert_co2e, 2),
        "irrigation_co2e_kg": round(irr_co2e, 2),
        "machinery_co2e_kg": round(machinery_co2e, 2),
        "total_co2e_kg": round(total, 2),
        "n_applied_kg": round(n_applied, 2),
        "irrigation_mm_used": round(irrigation_mm, 1),
        "machinery_hours_used": round(machinery_hours, 2),
    }


def carbon_credit_value(co2e_saved_kg: float, currency: str = "USD") -> dict:
    tons_saved = co2e_saved_kg / 1000.0
    usd = tons_saved * CARBON_CREDIT_USD_PER_TON
    inr = usd * 83.0  # illustrative FX, stated as illustrative in the UI
    return {
        "co2e_saved_ton": round(tons_saved, 4),
        "value_usd": round(usd, 2),
        "value_inr": round(inr, 2),
    }
