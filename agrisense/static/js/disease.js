const imageInput = document.getElementById("image");
if (imageInput) {
  imageInput.addEventListener("change", () => {
    const file = imageInput.files[0];
    if (!file) return;
    const preview = document.getElementById("preview");
    preview.src = URL.createObjectURL(file);
    preview.style.display = "block";
  });
}

const diseaseForm = document.getElementById("disease-form");
if (diseaseForm) {
  diseaseForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = imageInput.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("image", file);

    try {
      const res = await fetch("/api/disease/predict", { method: "POST", body: formData });
      const result = await res.json();
      if (!res.ok) throw new Error(result.error || "Prediction failed");

      document.getElementById("disease-results").style.display = "block";
      document.getElementById("disease-name").textContent =
        result.prediction.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
      document.getElementById("disease-confidence").textContent =
        `Confidence: ${(result.confidence * 100).toFixed(1)}%`;
      document.getElementById("disease-summary").textContent = result.summary;

      const list = document.getElementById("disease-prevention");
      list.innerHTML = "";
      result.prevention.forEach(p => {
        const li = document.createElement("li");
        li.textContent = p;
        list.appendChild(li);
      });
    } catch (err) {
      alert(err.message);
    }
  });
}
