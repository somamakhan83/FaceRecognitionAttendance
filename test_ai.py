from insightface.app import FaceAnalysis

print("Loading AI Model...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(ctx_id=-1, det_size=(640, 640))

print("AI MODEL LOADED SUCCESSFULLY")
print("Detection and Recognition Ready")