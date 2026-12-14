let breakdownChart = null;

async function loadOptions() {
  const [soils, crops] = await Promise.all([
    fetchJSON("/api/soil-types"),
    fetchJSON("/api/crops"),
  ]);
  const soilSelect = document.getElementById("soil_type");
  soils.forEach(s => soilSelect.add(new Option(s, s)));
  const cropSelect = document.getElementById("crop");
  crops.forEach(c => cropSelect.add(new Option(c.charAt(0).toUpperCase() + c.slice(1), c)));
}

function renderChart(breakdown) {
  const ctx = document.getElementById("breakdown-chart").getContext("2d");
  const data = {
    labels: ["Fertilizer", "Irrigation", "Machinery"],
    datasets: [{
      data: [breakdown.fertilizer_co2e_kg, breakdown.irrigation_co2e_kg, breakdown.machinery_co2e_kg],
      backgroundColor: ["#2e7d32", "#66bb6a", "#a5d6a7"],
    }],
  };
  if (breakdownChart) breakdownChart.destroy();
  breakdownChart = new Chart(ctx, { type: "doughnut", data, options: { plugins: { legend: { position: "bottom" } } } });
}

document.getElementById("carbon-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    soil_type: document.getElementById("soil_type").value,
    crop: document.getElementById("crop").value,
    temperature: document.getElementById("temperature").value,
    area_ha: document.getElementById("area_ha").value,
    irrigation_type: document.getElementById("irrigation_type").value,
    tillage: document.getElementById("tillage").value,
    organic_pct: document.getElementById("organic_pct").value,
  };

  try {
    const result = await fetchJSON("/api/carbon-analysis", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    document.getElementById("results-panel").style.display = "block";
    const badge = document.getElementById("level-badge");
    badge.textContent = result.level + " Carbon Footprint";
    badge.className = "level-badge level-" + result.level;

    document.getElementById("total-co2").textContent = `${result.total_co2_kg} kg CO2e`;
    document.getElementById("summary-text").textContent = result.summary;

    renderChart(result.breakdown);

    const list = document.getElementById("recommendations-list");
    list.innerHTML = "";
    result.recommendations.forEach(r => {
      const li = document.createElement("li");
      li.textContent = r;
      list.appendChild(li);
    });

    document.getElementById("credit-text").textContent =
      `Switching to the greener alternative for this crop/soil could save ${result.greener_alternative.co2e_saved_kg} kg CO2e ` +
      `(≈ $${result.carbon_credit_value.value_usd} / ₹${result.carbon_credit_value.value_inr}).`;
  } catch (err) {
    alert(err.message);
  }
});

loadOptions();
