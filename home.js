const imageUpload = document.getElementById("imageUpload");
const previewBox = document.getElementById("previewBox");
const selectedFile = document.getElementById("selectedFile");
const uploadedCount = document.getElementById("uploadedCount");
const captionCount = document.getElementById("captionCount");
const segmentCount = document.getElementById("segmentCount");
const captionStatus = document.getElementById("captionStatus");
const segmentationStatus = document.getElementById("segmentationStatus");
const resultStatus = document.getElementById("resultStatus");

imageUpload.addEventListener("change", () => {
  const file = imageUpload.files[0];

  if (!file) {
    selectedFile.textContent = "No file selected";
    previewBox.innerHTML = "<p>No image selected yet.</p>";
    uploadedCount.textContent = "0";
    captionCount.textContent = "0";
    segmentCount.textContent = "0";
    return;
  }

  const imageUrl = URL.createObjectURL(file);

  selectedFile.textContent = file.name;
  previewBox.innerHTML = `<img src="${imageUrl}" alt="Selected image preview">`;
  uploadedCount.textContent = "1";
  captionCount.textContent = "Ready";
  segmentCount.textContent = "Ready";
  captionStatus.textContent = "Image selected. Open the AI app, upload this image, and click Run Analysis to generate a caption.";
  segmentationStatus.textContent = "Image selected. The AI app will create the segmentation overlay and dominant class result.";
  resultStatus.textContent = "Results can be downloaded from the AI app after analysis is complete.";
});
