import cv2
from insightface.app import FaceAnalysis

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(ctx_id=-1, det_size=(640, 640))

img = cv2.imread("test_images/test.jpg")

if img is None:
    print("Image not found")
else:
    faces = app.get(img)

    print("Total Faces:", len(faces))

    for face in faces:
        print("Face Detected")
        print("Confidence:", face.det_score)
        print("Embedding Size:", len(face.normed_embedding))

    output = app.draw_on(img, faces)
    cv2.imwrite("face_result.jpg", output)

    print("Result saved: face_result.jpg")