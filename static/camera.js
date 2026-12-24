const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const captureBtn = document.getElementById("capture");
const photoInput = document.getElementById("photo");
const status = document.getElementById("captureStatus");

async function startCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: true
        });

        video.srcObject = stream;
        status.textContent = "Camera is ready";
    } catch (error) {
        status.textContent = "Camera access denied or unavailable";
    }
}

captureBtn.addEventListener("click", function() {
    if (!video.videoWidth) {
        status.textContent = "Camera is not ready";
        return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0);

    photoInput.value = canvas.toDataURL("image/jpeg");
    status.textContent = "Face captured successfully!";
});

startCamera();