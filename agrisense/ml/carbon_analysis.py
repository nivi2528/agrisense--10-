"""
Module A — Carbon Analysis Engine.

Pipeline: soil + crop + temperature
  -> rule-based CO2e footprint (carbon_calculator.py)
  -> DL correction ratio (trained MLPRegressor, soil-organic-carbon aware)
  -> crop-relative Low/Medium/High classification
  -> source breakdown
  -> targeted recommendations (by dominant emission source)
  -> carbon-credit value of switching to a greener scenario
"""

import os
import joblib
import numpy as np

from ml.carbon_calculator import compute_footprint, carbon_credit_value
from ml.soil_types import SOIL_TYPES, get_soil
from ml.crop_profiles import get_crop

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")

_model = None
_scaler = None


def _load_model():
    global _model, _scaler
    if _model is None:
        model_path = os.path.join(MODELS_DIR, "carbon_correction_mlp.joblib")
        scaler_path = os.path.join(MODELS_DIR, "carbon_correction_scaler.joblib")
        if os.path.exists(model_path) and os.path.exists(scaler_path):
            _model = joblib.load(model_path)
            _scaler = joblib.load(scaler_path)
        else:
            _model = False  # sentinel: not available, fall back to no correction
    return _model, _scaler


def dl_correction_ratio(soil_type: str, crop: str, temperature_c: float,
                         n_applied_kg: float, residue_factor: float = 0.3) -> float:
    """Returns the learned correction ratio, or 1.0 (no-op) if the model
    hasn't been trained yet."""
    model, scaler = _load_model()
    if not model:
        return 1.0

    soil = get_soil(soil_type)
    crop_p = get_crop(crop)
    features = np.array([[
        soil["organic_carbon_pct"],
        soil["fertility_multiplier"],
        soil["water_retention"],
        n_applied_kg,
        temperature_c,
        crop_p["irrigation_mm"],
        crop_p["machinery_hours_ha"],
        residue_factor,
    ]])
    features_s = scaler.transform(features)
    ratio = float(model.predict(features_s)[0])
    return float(np.clip(ratio, 0.5, 1.3))


RECOMMENDATIONS = {
    "fertilizer": [
        "Switch to split/staged nitrogen application instead of one large dose — cuts N2O losses by 15-25% without losing yield.",
        "Get a soil nutrient test before the season — most farms over-apply N relative to what the soil actually needs.",
        "Introduce a legume in rotation (chickpea, soybean) to fix nitrogen naturally and reduce next season's fertilizer need.",
        "Switch to a slow-release or coated urea formulation to reduce volatilization losses.",
    ],
    "irrigation": [
        "Move to drip or sprinkler irrigation — typically cuts water (and pumping-energy CO2e) by 30-50% versus flood irrigation.",
        "Irrigate early morning or evening to cut evaporative loss, especially important at higher temperatures.",
        "Switch the pump from diesel to a canal/electric grid connection where available — irrigation emission factor drops 3-5x.",
        "Use soil-moisture sensors or the simple 'finger test' before each irrigation cycle to avoid over-watering.",
    ],
    "machinery": [
        "Move from conventional tillage to reduced or no-till — cuts machinery diesel hours by 30-60%.",
        "Combine operations (e.g. combined tillage + seeding pass) to reduce total tractor hours per hectare.",
        "Keep machinery well-maintained and correctly tired/geared — poor maintenance can add 10-15% extra fuel burn.",
        "Consider custom-hiring newer, more fuel-efficient machinery instead of older equipment for the heaviest operations.",
    ],
}


def classify_level(total_co2e: float, best_case: float, worst_case: float) -> str:
    """Classifies relative to THIS crop's own best/worst case — keeps the
    Low/Medium/High label fair across crops instead of using one universal
    kg cutoff (a rice paddy will always emit more than a lentil field, and
    that's not a farming-practice failure)."""
    if worst_case <= best_case:
        return "Medium"
    position = (total_co2e - best_case) / (worst_case - best_case)
    if position < 0.35:
        return "Low"
    elif position < 0.70:
        return "Medium"
    else:
        return "High"


def compare_scenarios(crop: str, soil_type: str, temperature_c: float, area_ha: float):
    """Computes this crop's best-case (greenest realistic practice) and
    worst-case (least efficient realistic practice) footprints, for
    crop-relative classification and the 'greener alternative' comparison."""
    best = compute_footprint(crop, soil_type, temperature_c, area_ha,
                              irrigation_type="electric", tillage="no_till", organic_pct=0.3)
    worst = compute_footprint(crop, soil_type, temperature_c, area_ha,
                               irrigation_type="diesel", tillage="conventional", organic_pct=0.0)
    return best, worst


def analyze(crop: str, soil_type: str, temperature_c: float, area_ha: float = 1.0,
            irrigation_type: str = "diesel", tillage: str = "conventional",
            organic_pct: float = 0.0) -> dict:

    raw = compute_footprint(crop, soil_type, temperature_c, area_ha,
                             irrigation_type, tillage, organic_pct)

    ratio = dl_correction_ratio(soil_type, crop, temperature_c,
                                raw["n_applied_kg"], residue_factor=organic_pct)

    corrected_total = round(raw["total_co2e_kg"] * ratio, 2)
    # Distribute the correction proportionally across the three sources
    breakdown = {
        "fertilizer_co2e_kg": round(raw["fertilizer_co2e_kg"] * ratio, 2),
        "irrigation_co2e_kg": round(raw["irrigation_co2e_kg"] * ratio, 2),
        "machinery_co2e_kg": round(raw["machinery_co2e_kg"] * ratio, 2),
    }

    dominant_source = max(
        ("fertilizer", breakdown["fertilizer_co2e_kg"]),
        ("irrigation", breakdown["irrigation_co2e_kg"]),
        ("machinery", breakdown["machinery_co2e_kg"]),
        key=lambda x: x[1],
    )[0]

    best, worst = compare_scenarios(crop, soil_type, temperature_c, area_ha)
    best_total = best["total_co2e_kg"] * dl_correction_ratio(soil_type, crop, temperature_c, best["n_applied_kg"], 0.3)
    worst_total = worst["total_co2e_kg"] * dl_correction_ratio(soil_type, crop, temperature_c, worst["n_applied_kg"], 0.0)

    level = classify_level(corrected_total, best_total, worst_total)

    co2e_saved = max(0.0, corrected_total - best_total)
    credit = carbon_credit_value(co2e_saved)

    recs = RECOMMENDATIONS[dominant_source][:3]

    pct_breakdown = {
        k: round(100 * v / corrected_total, 1) if corrected_total > 0 else 0.0
        for k, v in breakdown.items()
    }

    return {
        "crop": crop,
        "soil_type": soil_type,
        "temperature_c": temperature_c,
        "area_ha": area_ha,
        "level": level,
        "total_co2_kg": corrected_total,
        "raw_total_co2_kg": raw["total_co2e_kg"],
        "dl_correction_ratio": round(ratio, 4),
        "breakdown": breakdown,
        "breakdown_pct": pct_breakdown,
        "dominant_source": dominant_source,
        "recommendations": recs,
        "carbon_credit_value": credit,
        "greener_alternative": {
            "total_co2_kg": round(best_total, 2),
            "co2e_saved_kg": round(co2e_saved, 2),
        },
        "scenario_range": {
            "best_case_kg": round(best_total, 2),
            "worst_case_kg": round(worst_total, 2),
        },
    }
