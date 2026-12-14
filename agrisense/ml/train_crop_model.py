"""
Legacy module (not wired into the current dashboard — see README section 5).
Trains a Random Forest crop recommender on data/crop_data.csv.
Run: python3 ml/generate_crop_data.py && python3 ml/train_crop_model.py
"""
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(HERE, "data", "crop_data.csv")
MODELS_DIR = os.path.join(HERE, "models")


def main():
    if not os.path.exists(DATA_PATH):
        raise SystemExit("Run ml/generate_crop_data.py first.")

    df = pd.read_csv(DATA_PATH)
    soil_encoder = LabelEncoder().fit(df["soil_type"])
    crop_encoder = LabelEncoder().fit(df["crop"])

    X = df.copy()
    X["soil_type"] = soil_encoder.transform(X["soil_type"])
    y = crop_encoder.transform(df["crop"])
    X = X[["soil_type", "rainfall_mm", "temperature_c", "humidity_pct", "organic_carbon_pct"]]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestClassifier(n_estimators=60, max_depth=8, random_state=42)
    model.fit(X_train, y_train)

    acc = accuracy_score(y_test, model.predict(X_test))
    print(f"Test accuracy: {acc:.4f}")

    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(model, os.path.join(MODELS_DIR, "crop_recommender_rf.joblib"))
    joblib.dump(soil_encoder, os.path.join(MODELS_DIR, "crop_soil_encoder.joblib"))
    joblib.dump(crop_encoder, os.path.join(MODELS_DIR, "crop_label_encoder.joblib"))
    print(f"Saved model + encoders to {MODELS_DIR}")


if __name__ == "__main__":
    main()
