from face_engine import FaceEngine

engine = FaceEngine()

with open("test_images/test.jpg", "rb") as f:
    image1 = f.read()

with open("test_images/test.jpg", "rb") as f:
    image2 = f.read()

embedding1 = engine.embedding_from_bytes(image1)
embedding2 = engine.embedding_from_bytes(image2)

score = engine.similarity(embedding1, embedding2)

print("Similarity Score:", score)