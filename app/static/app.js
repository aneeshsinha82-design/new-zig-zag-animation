const form = document.querySelector("#processor");
const fileInput = document.querySelector("#video");
const fileLabel = document.querySelector("#file-label");
const statusLine = document.querySelector("#status");
const submitButton = document.querySelector("#submit");

const rangeBindings = [
  ["smoothing", "smooth-value", value => value],
  ["color_levels", "color-value", value => value],
  ["edge_strength", "edge-value", value => value],
  ["scale", "scale-value", value => value + "%"],
];
for (const [inputId, outputId, format] of rangeBindings) {
  const input = document.getElementById(inputId);
  const output = document.getElementById(outputId);
  input.addEventListener("input", () => output.value = format(input.value));
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files?.[0];
  fileLabel.textContent = file ? file.name : "Drop a video here or browse";
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const file = fileInput.files?.[0];
  if (!file) {
    statusLine.textContent = "Choose a video before rendering.";
    return;
  }
  if (file.size > 500 * 1024 * 1024) {
    statusLine.textContent = "This file exceeds the 500 MB upload limit.";
    return;
  }

  submitButton.disabled = true;
  submitButton.querySelector("span:first-child").textContent = "Processing video…";
  statusLine.textContent = "Uploading and processing frames. Keep this tab open.";
  try {
    const data = new FormData(form);
    data.set("scale", String(Number(data.get("scale")) / 100));
    const response = await fetch("/api/process", { method: "POST", body: data });
    if (!response.ok) {
      let message = "Processing failed.";
      try {
        const body = await response.json();
        message = body.detail || message;
      } catch {}
      throw new Error(message);
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const download = document.createElement("a");
    download.href = url;
    download.download = "zigzag-animation.mp4";
    document.body.appendChild(download);
    download.click();
    download.remove();
    statusLine.textContent = "Done. Your stylized video download has started.";
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (error) {
    statusLine.textContent = error.message || "Something went wrong.";
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector("span:first-child").textContent = "Render stylized video";
  }
});
