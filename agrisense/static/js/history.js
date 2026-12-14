async function loadHistory() {
  const data = await fetchJSON("/api/history?limit=50");
  document.getElementById("total-saved").textContent = data.total_co2_saved_kg;
  document.getElementById("backend-name").textContent = data.backend;

  const body = document.getElementById("history-body");
  body.innerHTML = "";
  data.records.forEach(r => {
    const tr = document.createElement("tr");
    const date = new Date((r.created_at || 0) * 1000).toLocaleString();
    tr.innerHTML = `
      <td>${date}</td>
      <td>${r.crop || ""}</td>
      <td>${r.soil_type || ""}</td>
      <td><span class="level-badge level-${r.level}">${r.level || ""}</span></td>
      <td>${r.total_co2_kg ?? ""}</td>
      <td>${r.dominant_source || ""}</td>
    `;
    body.appendChild(tr);
  });
}

loadHistory();
