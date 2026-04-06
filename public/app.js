const form = document.getElementById("upload-form");
const fileInput = document.getElementById("excel");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");
const previewEl = document.getElementById("poster-preview");
const downloadLinkEl = document.getElementById("download-link");
const submitBtn = document.getElementById("submit-btn");

let currentObjectUrl = null;

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.style.color = isError ? "#9a3e2b" : "";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const file = fileInput.files?.[0];
  if (!file) {
    setStatus("请先选择一个 Excel 文件。", true);
    return;
  }

  const formData = new FormData();
  formData.append("excel", file);

  submitBtn.disabled = true;
  submitBtn.textContent = "生成中...";
  setStatus("正在上传 Excel 并生成海报，请稍候...");

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const payload = await response.json().catch(() => ({ detail: "海报生成失败。" }));
      throw new Error(payload.detail || "海报生成失败。");
    }

    const blob = await response.blob();
    if (currentObjectUrl) {
      URL.revokeObjectURL(currentObjectUrl);
    }
    currentObjectUrl = URL.createObjectURL(blob);

    previewEl.src = currentObjectUrl;
    downloadLinkEl.href = currentObjectUrl;
    resultEl.classList.remove("hidden");
    setStatus("海报生成成功，可以直接预览或下载。");
  } catch (error) {
    setStatus(error.message || "海报生成失败。", true);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "生成海报";
  }
});
