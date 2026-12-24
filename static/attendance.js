const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const result = document.getElementById("result");

let cameraStream;
let scanning = false;
let lastMessage = "";

async function startCamera() {
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: true
        });

        video.srcObject = cameraStream;

        await video.play();

        result.textContent = "Camera Ready - Face Scan Starting...";

        setInterval(scanFace, 2000);

    } catch (error) {
        result.textContent = "Camera access denied";
    }
}

async function scanFace() {

    if (scanning || !video.videoWidth) {
        return;
    }

    scanning = true;

    try {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;

        canvas.getContext("2d").drawImage(video, 0, 0);

        const photo = canvas.toDataURL("image/jpeg");

        const response = await fetch("/api/recognize", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ photo: photo })
        });

        const data = await response.json();

        if (data.status === "success") {
            const message = "Attendance Marked: " +
                data.name + " | Roll No: " + data.roll_no;

            if (lastMessage !== message) {
                result.textContent = message;
                lastMessage = message;
            }
        } else {
            result.textContent = data.message || "Face not recognized";
            lastMessage = "";
        }

    } catch (error) {
        result.textContent = "Server connection error";
    } finally {
        scanning = false;
    }
}

startCamera();