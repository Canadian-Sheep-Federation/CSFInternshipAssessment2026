import chromadb
from pathlib import Path
from transformers import AutoImageProcessor, AutoModel
import torch
import chromadb
from ultralytics import YOLO
from PIL import Image

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection(name="dogs")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

processor = AutoImageProcessor.from_pretrained("facebook/dinov2-large")
dino_model = AutoModel.from_pretrained("facebook/dinov2-large").to(device).eval()

yolo_model = YOLO("yolov8n.pt")
yolo_model.to(device)

# COCO dataset class index for "dog"
DOG_CLASS_ID = 16

# Loop through detections
def crop_and_embed(image_path: str):
    results = yolo_model(image_path)
    image = Image.open(image_path)
    for result in results:
        boxes = result.boxes
        for box in boxes:
            class_id = int(box.cls[0])
            # Check if detected object is a dog
            if class_id == DOG_CLASS_ID:

                # Get bounding box coordinates
                x1, y1, x2, y2 = box.xyxy[0]

                # Convert to integers
                x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])

                # Crop dog region
                cropped_dog = image.crop((x1, y1, x2, y2))
                inputs = processor(images=cropped_dog, return_tensors="pt").to(device)
                with torch.no_grad():
                    out = dino_model(**inputs)
                embeddings = torch.nn.functional.normalize(out.pooler_output, dim=-1).cpu().numpy()
                return embeddings
            
# call function to crop and embed query image
embedding = crop_and_embed() # paste url here
results = collection.query(query_embeddings=embedding, n_results=5)
print(results)
image_results = []
for metadata in results["metadatas"]:
    print(metadata)
    for i in range(len(metadata)):
        image_results.append(metadata[i]["source"])
# print(image_results)

results_dict = dict(zip(results["distances"][0], image_results))

for key, value in results_dict.items():
    match_percent = round(1/(1+key), 3)*100
    print(f"{match_percent}% match, source: {value}")
