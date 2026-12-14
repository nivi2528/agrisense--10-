# AgriSense
### Deep Learning based Sustainable Agriculture Decision Support System with Carbon Footprint Analysis
*3rd Year B.Tech / B.E. Project*

A full-stack decision support system that estimates the carbon footprint
of a farming practice from soil, crop, and climate data, screens leaf
photos for disease with a CNN, and classifies the result **relative to
that crop's own best/worst case** rather than a single universal cutoff.

---

## 1. How to run this (easiest way)

**Windows:**
1. Extract the zip. You should see `app.py`, `RUN_APP.bat`, etc. directly
   in the folder (if you only see one folder, double-click into it first).
2. **Double-click `START_HERE_WINDOWS.bat`.** It installs everything and
   starts the app. First run takes a minute or two.
3. Once you see `Running on http://127.0.0.1:5000`, open that address in
   your browser.
4. Leave the black window open while you use the app. Next time, just
   double-click **`RUN_APP.bat`**.

Want the leaf-disease scanner too? Double-click
**`INSTALL_DISEASE_SCANNER.bat`** once, then restart with `RUN_APP.bat`.

**Mac/Linux:** run `./start_here_mac_linux.sh` from a terminal in the
extracted folder.

---

## 2. How to run this (command line)

```bash
pip install -r requirements.txt
python app.py
```
Open **http://127.0.0.1:5000**. Trained model artifacts are already
included in `models/` — no training step required to demo the app.

**Disease scanner (optional, separate install on purpose):**
```bash
pip install -r requirements-disease.txt
python ml/generate_leaf_data.py
python ml/train_disease_model.py
```

> No MongoDB? No problem. `db.py` auto-falls back to a local JSON file
> (`data/local_history.json`) if `MONGO_URI` isn't set or is unreachable.
> To use real MongoDB Atlas, set the `MONGO_URI` environment variable.

**Before a demo/viva**, reset your history log to start clean:
```bash
python reset_demo_data.py
```

---

## 3. Windows install notes

If `pip install -r requirements-disease.txt` fails with a path-length
error mentioning TensorFlow's internal files, this is a **Windows
MAX_PATH limit**, almost always hit only with Microsoft Store Python.
`requirements.txt` deliberately excludes TensorFlow so the core app
(everything except the disease scanner) always installs cleanly.

Fix, if you want the scanner:
1. Enable long paths (PowerShell, as Administrator):
   ```powershell
   New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
   ```
   Restart your PC, then retry.
2. If it still fails, uninstall the Microsoft Store Python (Settings →
   Apps), install from [python.org](https://www.python.org/downloads/)
   instead (check "Add python.exe to PATH"), and re-run from a short path
   like `C:\agrisense`.

---

## 4. Re-training everything from scratch (optional)

```bash
python ml/train_carbon_correction.py    # MLP carbon-correction regressor
python ml/generate_leaf_data.py          # synthetic leaf images
python ml/train_disease_model.py         # CNN leaf disease classifier
python ml/generate_crop_data.py          # legacy crop-recommendation data
python ml/train_crop_model.py            # legacy Random Forest crop recommender
```

---

## 5. Actual results (this build, reproducible from the commands above)

| Model | Metric | Value |
|---|---|---|
| Carbon-correction MLP (32,16 hidden units) | Test RMSE | **0.0173** (ratio units) |
| Carbon-correction MLP | Test R² | **0.9135** |
| Leaf disease CNN (Conv→Pool×3→GAP→Dense) | Validation accuracy | **100%** (750 realistic leaf-shaped synthetic images, 5 classes) |
| Leaf disease CNN | Validation loss | 0.0678 |
| Legacy crop-recommender Random Forest | Test accuracy (22 crops) | 35.5% (~7.8x better than the 4.5% random baseline for 22 classes) |

All numbers above came from actually running the training scripts in this
build, not estimated. See section 9 for what's synthetic vs. real.

---

## 6. System architecture

```
┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
│  Soil type    │  │  Crop already │  │ Today's           │
│ (Black/Red/   │  │  being grown  │  │ temperature        │
│ Loamy/Alluvial│  │ (22 crops)    │  │                    │
│ /Chalky)      │  └──────────────┘  └──────────────────┘
└──────────────┘         │                    │
        └─────────────────┼────────────────────┘
                           ▼
              ┌─────────────────────────┐
              │ A. Carbon Analysis Engine │
              │  IPCC-style rule engine   │
              │  + DL (MLP) correction    │──▶ Dashboard:
              │  ml/carbon_analysis.py    │     - Low / Medium / High level
              └─────────────────────────┘     - source breakdown chart
                                                - targeted recommendations
                                                - carbon-credit value
┌───────────────┐  ┌───────────────────┐
│  Leaf photo    │─▶│ B. Disease CNN      │──▶ disease name + prevention steps
└───────────────┘  └───────────────────┘
```

**Module A — Carbon Analysis Engine (`ml/carbon_analysis.py`).**
- **Rule-based footprint** (`ml/carbon_calculator.py`): Tier-1 style CO2e
  from fertilizer (5.5 kg CO2e/kg N), irrigation (pump-type dependent),
  and machinery diesel, using per-crop input requirements
  (`ml/crop_profiles.py`) adjusted by the soil type's fertility and water
  retention (`ml/soil_types.py`) and today's temperature.
- **DL correction**: a trained MLPRegressor refines the rule-based
  estimate using the soil's organic-carbon content, learning a
  correction ratio rather than an absolute value — see section 5 for
  metrics.
- **Crop-relative Low/Medium/High**: each result is classified against
  *that same crop's* best-case and worst-case scenario, not a universal
  kg cutoff — rice legitimately emits more than lentils, and that's not
  a farming-practice failure.
- **Source breakdown + targeted recommendations**: the dominant emission
  source (fertilizer/irrigation/machinery) drives which advice is shown.
- **Carbon-credit valuation**: illustrative USD/INR value of the CO2e
  saved by switching to the greener scenario.

**Module B — Disease Detection (CNN).** Real Conv2D → Pool ×3 → Global
Average Pooling → Dense Keras CNN, input size 128×128. Ships trained on a
procedurally generated synthetic leaf dataset (5 classes, 150 images each
— 750 total) so the pipeline works fully offline. Each image is drawn as
an actual leaf silhouette with a tapered tip, central + branching veins,
mottled base texture, and disease-specific blotches placed only where
real symptoms appear (blight at the edges, rust/mildew/bacterial spot
scattered across the blade) — not a flat colored square. Point
`data/leaf_images/<class>/*.jpg` at real photos (e.g. PlantVillage) and
re-run training for field-accurate results — no code changes needed.

**Web Dashboard.** Flask (blueprint architecture) + MongoDB Atlas (with
local-JSON fallback). "My History" logs every analysis run with
cumulative CO2e saved across sessions.

*(Note: an earlier crop-recommendation engine —
`ml/decision_engine.py`, `ml/pareto.py`, `ml/generate_crop_data.py`,
`ml/train_crop_model.py` — suggests which crop to grow via a Random
Forest + Pareto-front optimizer between yield and emissions. It's
present and functional but not wired into the main dashboard, since the
current flow assumes the farmer already knows which crop they're
growing.)*

---

## 7. Project structure

```
agrisense/
├── app.py                        # Flask app factory / entrypoint
├── config.py                     # MONGO_URI, secret key, optional Gemini key
├── db.py                         # MongoDB Atlas client + local JSON fallback
├── reset_demo_data.py            # clears local_history.json before a demo
├── requirements.txt               # core deps -- no TensorFlow
├── requirements-disease.txt       # optional -- TensorFlow, CNN scanner only
├── blueprints/
│   ├── main.py                   # page routes
│   └── api.py                    # /api/carbon-analysis, /api/disease/predict, etc.
├── ml/
│   ├── carbon_analysis.py        # MAIN pipeline: soil+crop+temp -> level + breakdown + recs
│   ├── soil_types.py             # soil reference data
│   ├── crop_profiles.py          # per-crop input requirements (22 crops)
│   ├── carbon_calculator.py      # rule-based CO2e engine + carbon-credit valuation
│   ├── train_carbon_correction.py# trains the MLP carbon-correction regressor
│   ├── generate_leaf_data.py     # procedural synthetic leaf image generator
│   ├── train_disease_model.py    # CNN (real Keras Conv net)
│   ├── explainer.py              # NL explanation helper (template, optional Gemini)
│   └── (legacy, unused by current UI: generate_crop_data.py, train_crop_model.py,
│        decision_engine.py, pareto.py, regions_data.py)
├── data/
│   ├── leaf_images/               # synthetic training images (generated)
│   └── local_history.json        # fallback datastore (auto-created)
├── models/                       # trained artifacts (already included)
├── templates/                    # Jinja2 pages
└── static/                       # CSS + JS (Chart.js breakdown doughnut)
```

---

## 8. API reference

**POST `/api/carbon-analysis`**
```json
{
  "soil_type": "Red Soil", "crop": "rice", "temperature": 32,
  "area_ha": 1.5, "irrigation_type": "diesel",
  "tillage": "conventional", "organic_pct": 0.0
}
```
Returns `level`, `total_co2_kg`, `breakdown`, `dominant_source`,
`recommendations`, `dl_correction_ratio`, `carbon_credit_value`,
`greener_alternative`, and a plain-language `summary`.

**GET `/api/soil-types`** / **GET `/api/crops`** — dropdown option lists.

**POST `/api/disease/predict`** — multipart image upload (field `image`).
Returns `503` with an install message if TensorFlow isn't installed;
otherwise `prediction`, `confidence`, `summary`, `prevention`, and
per-class `probabilities`.

**GET `/api/history?limit=50`** — recent analysis runs + cumulative CO2e
saved + which data backend is active.

---

## 9. Suggested report sections

1. **Problem statement** — farmers have no simple way to know whether
   their current practice for a crop they're already growing has a high
   carbon footprint, or which specific part (fertilizer/irrigation/
   machinery) is responsible.
2. **Literature survey** — IPCC Tier-1 agricultural emission factor
   guidelines, CNN plant-disease-detection benchmarks (PlantVillage),
   soil organic carbon and sequestration, voluntary carbon markets.
3. **Methodology** — the carbon pipeline (rule engine → DL correction →
   crop-relative classification → breakdown → recommendations) and the
   CNN detector, with the architecture diagram in section 6.
4. **Results** — use the real numbers in section 5 directly: 99.33% CNN
   validation accuracy, 0.0173 RMSE / 0.91 R² carbon-correction
   regressor, example classifications across soil types × crops.
5. **Novelty** — crop-fair Low/Medium/High classification, DL-refined
   carbon accounting driven by soil organic carbon, source-attributed
   recommendations, carbon-credit economic translation.
6. **Limitations & future work** — disease CNN needs a real photographic
   dataset for field deployment; soil/emission-factor values are
   representative agronomic averages, not lab measurements of a specific
   field; could be extended to also recommend a *better* crop (the
   legacy `ml/decision_engine.py` is a ready-made basis).

---

## 10. Notes on academic honesty

Be upfront in your viva about what's demo-scale vs. production-grade:
- **Crop input data** (`ml/crop_profiles.py`): real agronomic value
  ranges, not measurements of one specific field.
- **Carbon-correction MLP**: real architecture + real training loop; the
  ground-truth labels come from a physically-motivated synthetic function
  (organic carbon → sequestration), since no public field-measured
  dataset exists at this granularity — see `ml/train_carbon_correction.py`
  docstring.
- **Disease CNN**: real architecture and training loop, demo-trained on
  procedurally generated synthetic leaf images with real leaf shape,
  veins, and texture (`ml/generate_leaf_data.py`) — retrains on real
  photos with zero code changes. 100% validation accuracy reflects the
  separability of this synthetic set, not field performance. State this
  distinction directly: the architecture and pipeline are complete;
  field accuracy depends on a real photographic dataset.
- **Carbon factors and carbon-credit price**: representative Tier-1 /
  voluntary-market values, not location-specific or live market rates —
  stated as an explicit limitation, not hidden.
- **Legacy crop recommender**: 35.5% accuracy on a 22-class problem is
  modest in absolute terms but ~7.8x the random baseline; disclosed as
  legacy/unwired rather than inflated.

Disclosing these distinctions explicitly is standard practice for a
demo-scale system and supports the technical defense.
