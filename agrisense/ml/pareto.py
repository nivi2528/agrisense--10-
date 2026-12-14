"""
Legacy module (not wired into the current dashboard — see README section 5).
Computes the Pareto-optimal trade-off frontier between yield and carbon
footprint across candidate crops, instead of collapsing both into one
arbitrary weighted score.
"""
from ml.crop_profiles import CROP_PROFILES
from ml.carbon_calculator import compute_footprint


def pareto_frontier(soil_type: str, temperature_c: float, candidates=None):
    """Returns the list of (crop, yield, co2e) points that are NOT
    dominated by any other candidate on both axes (higher yield AND
    lower emissions is strictly better; a point is dominated if some
    other point beats it on both)."""
    candidates = candidates or list(CROP_PROFILES.keys())
    points = []
    for crop in candidates:
        profile = CROP_PROFILES[crop]
        footprint = compute_footprint(crop, soil_type, temperature_c)
        points.append({
            "crop": crop,
            "yield_t_ha": profile["base_yield_t_ha"],
            "co2e_kg": footprint["total_co2e_kg"],
        })

    frontier = []
    for p in points:
        dominated = any(
            (q["yield_t_ha"] >= p["yield_t_ha"] and q["co2e_kg"] <= p["co2e_kg"] and q != p)
            for q in points
        )
        if not dominated:
            frontier.append(p)

    frontier.sort(key=lambda x: x["yield_t_ha"])
    return frontier
