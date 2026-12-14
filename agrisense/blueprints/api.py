import os
import json
import numpy as np
from flask import Blueprint, request, jsonify

import db
from ml.carbon_analysis import analyze
from ml.explainer import explain
from ml.soil_types import SOIL_NAMES
from ml.crop_profiles import CROP_NAMES

api_bp = Blueprint("api", __name__, url_prefix="/api")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(HERE, "models")

DISEASE_INFO = {
    "healthy": {
        "summary": "No visible disease pattern detected on this leaf.",
        "prevention": [
            "Keep up your current watering and spacing routine.",
            "Inspect leaves weekly during humid weeks — most diseases start subtly.",
            "Avoid overhead watering late in the day, which encourages fungal growth.",
        ],
    },
    "leaf_blight": {
        "summary": "Leaf blight — irregular brown/tan blotches, often starting at leaf tips or edges and spreading inward, caused by fungal or bacterial pathogens.",
        "prevention": [
            "Remove and destroy infected leaves promptly to stop spread.",
            "Improve airflow between plants — avoid overcrowding.",
            "Apply a copper-based fungicide at first sign of spotting.",
            "Rotate crops next season; avoid replanting the same family in this plot.",
        ],
    },
    "leaf_rust": {
        "summary": "Leaf rust — small orange/rust-colored pustules on the leaf surface, a fungal infection that spreads rapidly in warm, humid conditions.",
        "prevention": [
            "Apply a triazole or strobilurin fungicide at early pustule stage.",
            "Avoid excess nitrogen — lush growth is more rust-susceptible.",
            "Plant rust-resistant varieties next season if available.",
            "Remove volunteer plants and crop debris that can carry spores between seasons.",
        ],
    },
    "powdery_mildew": {
        "summary": "Powdery mildew — a white/grey powdery coating on leaves, a fungal infection favored by high humidity and poor airflow.",
        "prevention": [
            "Increase plant spacing to improve airflow.",
            "Apply a sulfur-based or potassium-bicarbonate fungicide spray.",
            "Water at the base of plants, not overhead, to keep leaves drier.",
            "Prune affected leaves and dispose of them away from the field.",
        ],
    },
    "bacterial_spot": {
        "summary": "Bacterial leaf spot — small, dark, water-soaked spots that may merge into larger dead patches, spread by splashing water.",
        "prevention": [
            "Avoid working in the field when leaves are wet — this spreads bacteria fast.",
            "Apply a copper-based bactericide as a preventive spray.",
            "Use drip irrigation instead of overhead sprinklers.",
            "Source certified disease-free seed/seedlings next season.",
        ],
    },
}

_disease_model = None
_disease_classes = None


def _load_disease_model():
    global _disease_model, _disease_classes
    if _disease_model is not None:
        return _disease_model, _disease_classes
    model_path = os.path.join(MODELS_DIR, "leaf_disease_cnn.keras")
    classes_path = os.path.join(MODELS_DIR, "leaf_disease_classes.json")
    if not (os.path.exists(model_path) and os.path.exists(classes_path)):
        _disease_model = False
        return False, None
    try:
        import tensorflow as tf
        _disease_model = tf.keras.models.load_model(model_path)
        with open(classes_path) as f:
            _disease_classes = json.load(f)
        return _disease_model, _disease_classes
    except Exception as e:
        print(f"[disease] TensorFlow not available or model failed to load: {e}")
        _disease_model = False
        return False, None


@api_bp.route("/soil-types")
def soil_types():
    return jsonify(SOIL_NAMES)


@api_bp.route("/crops")
def crops():
    return jsonify(sorted(CROP_NAMES))


@api_bp.route("/carbon-analysis", methods=["POST"])
def carbon_analysis():
    data = request.get_json(force=True) or {}
    try:
        result = analyze(
            crop=data.get("crop", "rice"),
            soil_type=data.get("soil_type", "Loamy Soil"),
            temperature_c=float(data.get("temperature", 25)),
            area_ha=float(data.get("area_ha", 1.0)),
            irrigation_type=data.get("irrigation_type", "diesel"),
            tillage=data.get("tillage", "conventional"),
            organic_pct=float(data.get("organic_pct", 0.0)),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    result["summary"] = explain(result)
    db.insert_record(result)
    return jsonify(result)


@api_bp.route("/disease/predict", methods=["POST"])
def disease_predict():
    model, class_names = _load_disease_model()
    if not model:
        return jsonify({
            "error": "Disease scanner not installed. Run: pip install -r requirements-disease.txt, "
                     "then python3 ml/generate_leaf_data.py && python3 ml/train_disease_model.py"
        }), 503

    if "image" not in request.files:
        return jsonify({"error": "No image file uploaded (expected form field 'image')."}), 400

    from PIL import Image
    file = request.files["image"]
    img = Image.open(file.stream).convert("RGB").resize((128, 128))
    arr = np.expand_dims(np.array(img), axis=0)

    probs = model.predict(arr, verbose=0)[0]
    idx = int(np.argmax(probs))
    predicted_class = class_names[idx]
    confidence = float(probs[idx])

    info = DISEASE_INFO.get(predicted_class, {"summary": "", "prevention": []})

    return jsonify({
        "prediction": predicted_class,
        "confidence": round(confidence, 4),
        "summary": info["summary"],
        "prevention": info["prevention"],
        "probabilities": {c: round(float(p), 4) for c, p in zip(class_names, probs)},
    })


@api_bp.route("/history")
def history():
    limit = int(request.args.get("limit", 20))
    return jsonify({
        "records": db.get_history(limit),
        "total_co2_saved_kg": db.total_co2_saved(),
        "backend": db.backend_name(),
    })
