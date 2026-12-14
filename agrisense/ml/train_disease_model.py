"""
Module B — Leaf Disease CNN.

Real Conv2D -> Pool -> Conv2D -> Pool -> GlobalAveragePooling -> Dense
Keras architecture, trained on the procedurally generated synthetic leaf
dataset in data/leaf_images/ so the whole pipeline works fully offline.

To get field-accurate results: delete data/leaf_images/, drop in real
photos organized as data/leaf_images/<class_name>/*.jpg (e.g. from the
public PlantVillage dataset), and re-run this script. No code changes
needed — the class list is inferred from the folder names.

Run: python3 ml/train_disease_model.py
Requires: requirements-disease.txt (TensorFlow)
Produces: models/leaf_disease_cnn.keras, models/leaf_disease_classes.json,
          models/leaf_disease_metrics.json
"""

import os
import json
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(HERE, "data", "leaf_images")
MODELS_DIR = os.path.join(HERE, "models")
IMG_SIZE = 128
BATCH_SIZE = 16
SEED = 42


def build_model(num_classes: int) -> keras.Model:
    model = keras.Sequential([
        layers.Input(shape=(IMG_SIZE, IMG_SIZE, 3)),
        layers.Rescaling(1.0 / 255),
        layers.Conv2D(16, 3, padding="same", activation="relu"),
        layers.MaxPooling2D(),
        layers.Conv2D(32, 3, padding="same", activation="relu"),
        layers.MaxPooling2D(),
        layers.Conv2D(64, 3, padding="same", activation="relu"),
        layers.GlobalAveragePooling2D(),
        layers.Dense(32, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(num_classes, activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def main():
    if not os.path.isdir(DATA_DIR) or not os.listdir(DATA_DIR):
        raise SystemExit(
            f"No data found in {DATA_DIR}. Run: python3 ml/generate_leaf_data.py "
            f"(or drop in real photos in the same folder structure)."
        )

    train_ds = keras.utils.image_dataset_from_directory(
        DATA_DIR, validation_split=0.25, subset="training", seed=SEED,
        image_size=(IMG_SIZE, IMG_SIZE), batch_size=BATCH_SIZE,
    )
    val_ds = keras.utils.image_dataset_from_directory(
        DATA_DIR, validation_split=0.25, subset="validation", seed=SEED,
        image_size=(IMG_SIZE, IMG_SIZE), batch_size=BATCH_SIZE,
    )

    class_names = train_ds.class_names
    print("Classes:", class_names)

    model = build_model(len(class_names))
    early_stop = keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=6, restore_best_weights=True)

    history = model.fit(train_ds, validation_data=val_ds, epochs=30, callbacks=[early_stop], verbose=2)

    val_loss, val_acc = model.evaluate(val_ds, verbose=0)
    print(f"Final validation accuracy: {val_acc:.4f}")
    print(f"Final validation loss:     {val_loss:.4f}")

    os.makedirs(MODELS_DIR, exist_ok=True)
    model.save(os.path.join(MODELS_DIR, "leaf_disease_cnn.keras"))
    with open(os.path.join(MODELS_DIR, "leaf_disease_classes.json"), "w") as f:
        json.dump(class_names, f)
    with open(os.path.join(MODELS_DIR, "leaf_disease_metrics.json"), "w") as f:
        json.dump({
            "val_accuracy": float(val_acc),
            "val_loss": float(val_loss),
            "epochs_run": len(history.history["loss"]),
            "n_classes": len(class_names),
            "dataset": "synthetic (procedurally generated) — see generate_leaf_data.py",
        }, f, indent=2)

    print(f"Saved model + classes + metrics to {MODELS_DIR}")


if __name__ == "__main__":
    main()
