import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import os
import argparse
import matplotlib.pyplot as plt

#argument parsing
parser = argparse.ArgumentParser(description="Dog Re-ID Pipeline")
parser.add_argument("--reference", required=True, help="Folder of reference images")
parser.add_argument("--query", required=True, help="Folder of query images")
parser.add_argument("--threshold", type=float, default=0.75, help="Match threshold (default 0.75)")
args = parser.parse_args()

#loading the model
print("Loading model...")
model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
model.eval()
print("Model loaded!\n")

#embedding the function
def get_embedding(image_path):
    image = Image.open(image_path).convert("RGB")
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        outputs = model.vision_model(**inputs)
        features = outputs.pooler_output
    features = features / features.norm(p=2, dim=-1, keepdim=True)
    return features

def load_folder(folder_path):
    embeddings = {}
    for filename in os.listdir(folder_path):
        if filename.lower().endswith((".jpg", ".jpeg", ".png")):
            path = os.path.join(folder_path, filename)
            print(f"  Processing {filename}...")
            embeddings[filename] = (get_embedding(path), path)
    return embeddings

#load and embed the images
print("Processing reference images...")
reference_data = load_folder(args.reference)

print("\nProcessing query images...")
query_data = load_folder(args.query)

#reference into one singualr vector
ref_vector = torch.stack([v for v, _ in reference_data.values()]).mean(dim=0)
ref_vector = ref_vector / ref_vector.norm(p=2, dim=-1, keepdim=True)

#score and rank the results
results = []
for filename, (embedding, path) in query_data.items():
    score = torch.nn.functional.cosine_similarity(ref_vector, embedding).item()
    results.append((filename, score, path))

results.sort(key=lambda x: x[1], reverse=True)

#print results
print("\n--- RESULTS (highest = most similar to reference) ---\n")
for filename, score, _ in results:
    bar = "✅ MATCH   " if score > args.threshold else "❌ NO MATCH"
    print(f"{bar} | {score:.4f} | {filename}")

#save the visualization
n = len(results)
fig, axes = plt.subplots(1, n, figsize=(4 * n, 5))
if n == 1:
    axes = [axes]

fig.suptitle("Dog Re-ID Results", fontsize=14, fontweight="bold")

for ax, (filename, score, path) in zip(axes, results):
    img = Image.open(path).convert("RGB").resize((224, 224))
    ax.imshow(img)
    match = score > args.threshold
    color = "green" if match else "red"
    ax.set_title(f"{'MATCH ✅' if match else 'NO MATCH ❌'}\n{score:.4f}", color=color, fontsize=10, fontweight="bold")
    ax.set_xlabel(filename, fontsize=7)
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
    for spine in ax.spines.values():
        spine.set_edgecolor(color)
        spine.set_linewidth(4)

plt.tight_layout()
plt.savefig("results.png", dpi=150, bbox_inches="tight")
print("\nSaved results.png!")
plt.show()