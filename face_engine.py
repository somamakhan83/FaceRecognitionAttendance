import cv2
import numpy as np
from insightface.app import FaceAnalysis

class FaceEngine:

    def __init__(self):
        self.app = FaceAnalysis(
            name="buffalo_s",
            providers=["CPUExecutionProvider"],
            allowed_modules=["detection", "recognition"]
        )
        self.app.prepare(
            ctx_id=-1,
            det_size=(320, 320)
        )

    def embedding_from_bytes(self, image_bytes):
        image_array = np.frombuffer(
            image_bytes, np.uint8
        )

        image = cv2.imdecode(
            image_array, cv2.IMREAD_COLOR
        )

        if image is None:
            raise ValueError("Invalid image")

        faces = self.app.get(image)

        if len(faces) != 1:
            raise ValueError("Exactly one face required")

        return np.array(
            faces[0].normed_embedding,
            dtype=np.float32
        )

    def similarity(self, embedding1, embedding2):
        a = np.array(embedding1, dtype=np.float32)
        b = np.array(embedding2, dtype=np.float32)

        return float(np.dot(a, b))
