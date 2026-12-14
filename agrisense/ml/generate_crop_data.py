"""
Legacy module (not wired into the current dashboard — see README section 5).
Generates a synthetic crop-recommendation training set from soil/climate
features, used by train_crop_model.py. Kept functional as a ready-made
basis for a future "recommend a better crop" extension.
"""
import os
import numpy as np
import pandas as pd

from ml.crop_profiles import CROP_PROFILES
from ml.soil_types import SOIL_TYPES

RNG = np.random.default_rng(11)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def generate(n_samples=4000):
    rows = []
    soil_names = list(SOIL_TYPES.keys())
    crop_names = list(CROP_PROFILES.keys())
    for _ in range(n_samples):
        soil_name = RNG.choice(soil_names)
        soil = SOIL_TYPES[soil_name]
        rainfall = RNG.uniform(200, 2000)
        temperature = RNG.uniform(10, 42)
        humidity = RNG.uniform(20, 95)

        # Pick the crop whose profile best matches these conditions, plus noise,
        # to create a learnable (not random) synthetic label.
        scores = {}
        for c, p in CROP_PROFILES.items():
            water_fit = -abs(p["irrigation_mm"] - rainfall) / 500
            fert_fit = -abs(p["fertilizer_kg_n_ha"] * soil["fertility_multiplier"] - 100) / 100
            scores[c] = water_fit + fert_fit + RNG.normal(0, 0.6)
        label = max(scores, key=scores.get)

        rows.append({
            "soil_type": soil_name,
            "rainfall_mm": round(rainfall, 1),
            "temperature_c": round(temperature, 1),
            "humidity_pct": round(humidity, 1),
            "organic_carbon_pct": soil["organic_carbon_pct"],
            "crop": label,
        })

    df = pd.DataFrame(rows)
    out_path = os.path.join(HERE, "data", "crop_data.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows to {out_path}")
    return df


if __name__ == "__main__":
    generate()
