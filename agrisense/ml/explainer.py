"""
Turns a structured analysis result into a short, plain-language summary.
Template-based by default (works fully offline). If config.GEMINI_API_KEY
is set, tries to enhance the summary via Gemini; falls back silently to
the template on any error (missing key, network, quota, etc.).
"""

import config

LEVEL_BLURB = {
    "Low": "This is a low footprint relative to other {crop} practices on {soil}.",
    "Medium": "This is a typical footprint for {crop} on {soil}.",
    "High": "This is a high footprint for {crop} on {soil}. See recommendations below.",
}


def template_summary(result: dict) -> str:
    crop = result["crop"]
    soil = result["soil_type"]
    level = result["level"]
    total = result["total_co2_kg"]
    dominant = result["dominant_source"]

    blurb = LEVEL_BLURB.get(level, "").format(crop=crop, soil=soil)
    return (
        f"{crop.capitalize()} on {soil} at {result['temperature_c']}°C over "
        f"{result['area_ha']} ha: {total} kg CO2e ({level}). "
        f"{dominant.capitalize()} accounts for "
        f"{result['breakdown_pct'][dominant + '_co2e_kg']}% of the total. {blurb}"
    )


def explain(result: dict) -> str:
    base = template_summary(result)
    if not config.GEMINI_API_KEY:
        return base
    try:
        import google.generativeai as genai
        genai.configure(api_key=config.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = (
            "Rewrite this farm carbon-footprint summary in 2 concise, professional "
            f"sentences. Keep every number exactly as given:\n\n{base}"
        )
        response = model.generate_content(prompt)
        text = (response.text or "").strip()
        return text if text else base
    except Exception:
        return base
