"""
Legacy module (not wired into the current dashboard — see README section 5).
Ties together the RF crop recommender + Pareto frontier for the OLD
"which crop should I grow" flow. Kept functional as a ready-made basis
for a future extension (see README limitations & future work).
"""
import os
import joblib
import numpy as np

from ml.pareto import pareto_frontier
from ml.soil_types import SOIL_TYPES

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(HERE, "models")


def recommend_crop(soil_type: str, rainfall_mm: float, temperature_c: float, humidity_pct: float) -> dict:
    model_path = os.path.join(MODELS_DIR, "crop_recommender_rf.joblib")
    soil_enc_path = os.path.join(MODELS_DIR, "crop_soil_encoder.joblib")
    crop_enc_path = os.path.join(MODELS_DIR, "crop_label_encoder.joblib")

    if not all(os.path.exists(p) for p in [model_path, soil_enc_path, crop_enc_path]):
        raise RuntimeError("Legacy crop model not trained. Run ml/generate_crop_data.py then ml/train_crop_model.py.")

    model = joblib.load(model_path)
    soil_encoder = joblib.load(soil_enc_path)
    crop_encoder = joblib.load(crop_enc_path)

    organic_carbon = SOIL_TYPES[soil_type]["organic_carbon_pct"]
    soil_code = soil_encoder.transform([soil_type])[0]
    X = np.array([[soil_code, rainfall_mm, temperature_c, humidity_pct, organic_carbon]])
    pred_code = model.predict(X)[0]
    crop = crop_encoder.inverse_transform([pred_code])[0]

    frontier = pareto_frontier(soil_type, temperature_c)

    return {"recommended_crop": crop, "pareto_frontier": frontier}
