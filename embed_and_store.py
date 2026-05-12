from pathlib import Path
from transformers import AutoImageProcessor, AutoModel
import torch
import chromadb
from ultralytics import YOLO
from PIL import Image
from tqdm import tqdm

IMAGES_DIR = Path(r"c:/Users/aycja/Downloads/images/Images")
CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "dogs"
DOG_CLASS_ID = 16
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

processor = AutoImageProcessor.from_pretrained("facebook/dinov2-large")
dino_model = AutoModel.from_pretrained("facebook/dinov2-large").to(device).eval()

yolo_model = YOLO("yolov8n.pt")
yolo_model.to(device)

client = chromadb.PersistentClient(path=CHROMA_DIR)
collection = client.get_or_create_collection(name=COLLECTION_NAME)

breed_dirs = sorted(p for p in IMAGES_DIR.iterdir() if p.is_dir())
counter = 0

for breed_dir in tqdm(breed_dirs, desc="breeds"):
    breed = breed_dir.name.split("-", 1)[1] if "-" in breed_dir.name else breed_dir.name
    image_paths = sorted(p for p in breed_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)

    for image_path in tqdm(image_paths, desc=breed, leave=False):
        try:
            image = Image.open(image_path).convert("RGB")
        except Exception as e:
            print(f"Skipping {image_path}: {e}")
            continue

        results = yolo_model(image, verbose=False)

        crops = []
        for result in results:
            for box in result.boxes:
                if int(box.cls[0]) != DOG_CLASS_ID:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                crops.append(image.crop((x1, y1, x2, y2)))

        if not crops:
            continue

        inputs = processor(images=crops, return_tensors="pt").to(device)
        with torch.no_grad():
            out = dino_model(**inputs)
        embeddings = torch.nn.functional.normalize(out.pooler_output, dim=-1).cpu().numpy()

        ids, vectors, metadatas = [], [], []
        for vec in embeddings:
            ids.append(f"{breed} - {counter}")
            vectors.append(vec.tolist())
            metadatas.append({"breed": breed, "source": str(image_path)})
            counter += 1

        collection.add(ids=ids, embeddings=vectors, metadatas=metadatas)

print(f"Done. Stored {collection.count()} embeddings in {CHROMA_DIR}/{COLLECTION_NAME}")
