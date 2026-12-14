"""
Trains the DL correction layer: a small MLPRegressor that predicts a
correction RATIO (true_footprint / rule_engine_footprint) from soil +
crop + climate features.

Why a correction ratio and not an absolute value? Because the rule engine
already gets the *scale* right (it's grounded in real emission factors);
what it's blind to is soil-specific carbon sequestration — organic-rich
soils net-absorb some of the emitted carbon back into the soil, which a
flat per-kg-N factor can't see. The MLP learns that adjustment.

The "ground truth" ratio here is generated from a physically-motivated
synthetic function (higher organic carbon -> lower ratio, non-linearly,
with crop-specific residue effects + noise) since no public field-measured
dataset of this kind exists at hectare granularity. This is disclosed as
a limitation in the report (README section 9) — the ARCHITECTURE and
TRAINING LOOP are real; the ground-truth labels are a synthetic physical
model, not lab measurements.

Run: python3 ml/train_carbon_correction.py
Produces: models/carbon_correction_mlp.joblib, models/carbon_correction_scaler.joblib
"""

import os
import sys
import numpy as np
import joblib
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml.soil_types import SOIL_TYPES
from ml.crop_profiles import CROP_PROFILES

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
RNG = np.random.default_rng(42)


def true_ratio(organic_carbon_pct, n_applied_kg, temperature_c, crop_residue_factor):
    """Physically-motivated synthetic ground truth for the correction ratio."""
    # Higher organic carbon -> more sequestration -> lower net ratio, saturating
    seq_effect = 0.30 * (1 - np.exp(-organic_carbon_pct / 0.5))
    # Heavier N applications create diminishing-return N2O spikes the linear
    # rule engine under/over-estimates
    n_nonlinearity = 0.04 * np.tanh((n_applied_kg - 100) / 80)
    # Temperature extremes slightly raise effective emissions (soil microbial activity)
    temp_effect = 0.01 * (abs(temperature_c - 25) / 15)
    # Crop residue return partially offsets fertilizer emissions
    residue_effect = 0.05 * crop_residue_factor

    ratio = 1.0 - seq_effect + n_nonlinearity + temp_effect - residue_effect
    return np.clip(ratio, 0.55, 1.25)


def generate_dataset(n_samples=6000):
    soil_names = list(SOIL_TYPES.keys())
    crop_names = list(CROP_PROFILES.keys())

    rows = []
    labels = []
    for _ in range(n_samples):
        soil = SOIL_TYPES[RNG.choice(soil_names)]
        crop = CROP_PROFILES[RNG.choice(crop_names)]
        temperature = RNG.uniform(10, 42)
        fert_mult = soil["fertility_multiplier"] * RNG.uniform(0.9, 1.1)
        n_applied = crop["fertilizer_kg_n_ha"] * fert_mult
        residue_factor = RNG.uniform(0.0, 1.0)  # varies by farmer practice

        features = [
            soil["organic_carbon_pct"],
            soil["fertility_multiplier"],
            soil["water_retention"],
            n_applied,
            temperature,
            crop["irrigation_mm"],
            crop["machinery_hours_ha"],
            residue_factor,
        ]
        ratio = true_ratio(soil["organic_carbon_pct"], n_applied, temperature, residue_factor)
        ratio += RNG.normal(0, 0.015)  # measurement-style noise

        rows.append(features)
        labels.append(ratio)

    X = np.array(rows, dtype=float)
    y = np.clip(np.array(labels, dtype=float), 0.5, 1.3)
    return X, y


def main():
    print("Generating synthetic training data...")
    X, y = generate_dataset(6000)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    print("Training MLPRegressor...")
    model = MLPRegressor(
        hidden_layer_sizes=(32, 16),
        activation="relu",
        solver="adam",
        alpha=1e-3,
        learning_rate_init=1e-3,
        max_iter=2000,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=25,
        random_state=42,
    )
    model.fit(X_train_s, y_train)

    preds = model.predict(X_test_s)
    rmse = mean_squared_error(y_test, preds) ** 0.5
    r2 = r2_score(y_test, preds)
    print(f"Test RMSE (ratio units): {rmse:.4f}")
    print(f"Test R^2:                {r2:.4f}")

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "carbon_correction_mlp.joblib"))
    joblib.dump(scaler, os.path.join(MODELS_DIR, "carbon_correction_scaler.joblib"))

    metrics = {"rmse": rmse, "r2": r2, "n_train": len(X_train), "n_test": len(X_test)}
    joblib.dump(metrics, os.path.join(MODELS_DIR, "carbon_correction_metrics.joblib"))
    print(f"Saved model + scaler + metrics to {MODELS_DIR}")


if __name__ == "__main__":
    main()
