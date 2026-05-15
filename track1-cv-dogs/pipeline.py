import os
import torch
import torchvision.transforms as transforms
import torchvision.models as models
from PIL import Image
import torch.nn.functional as F
import requests
from io import BytesIO
import matplotlib.pyplot as plt

class DogReIDPipeline:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Load pre-trained ResNet50 as our feature extractor
        # We remove the final classification layer to get the raw feature embeddings (2048-d)
        resnet = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        self.model = torch.nn.Sequential(*(list(resnet.children())[:-1]))
        self.model.eval()
        self.model.to(self.device)

        # Standard ImageNet normalization
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def get_embedding(self, image_path):
        if image_path.startswith('http'):
            response = requests.get(image_path)
            img = Image.open(BytesIO(response.content)).convert('RGB')
        else:
            img = Image.open(image_path).convert('RGB')
            
        tensor = self.transform(img).unsqueeze(0).to(self.device)
        with torch.no_grad():
            embedding = self.model(tensor)
            # Flatten from [1, 2048, 1, 1] to [1, 2048]
            embedding = torch.flatten(embedding, 1)
            # L2 normalize the embedding so we can use cosine similarity
            embedding = F.normalize(embedding, p=2, dim=1)
        return embedding, img

    def compare(self, reference_path, query_paths):
        ref_emb, ref_img = self.get_embedding(reference_path)
        
        results = []
        for q_path in query_paths:
            q_emb, q_img = self.get_embedding(q_path)
            # Compute Cosine Similarity
            similarity = F.cosine_similarity(ref_emb, q_emb).item()
            results.append((similarity, q_path, q_img))
            
        # Sort by highest similarity
        results.sort(key=lambda x: x[0], reverse=True)
        return ref_img, results

def evaluate_and_visualise():
    print("Initializing ReID Pipeline...")
    pipeline = DogReIDPipeline()
    
    print("Fetching sample dataset...")
    # Reference image
    reference = "https://images.unsplash.com/photo-1552053831-71594a27632d?auto=format&fit=crop&w=500&q=60"
    
    # Queries (simulating a mix of matches and non-matches)
    queries = [
        "https://images.unsplash.com/photo-1537151608828-ea2b11777ee8?auto=format&fit=crop&w=500&q=60", 
        "https://images.unsplash.com/photo-1583337130417-3346a1be7dee?auto=format&fit=crop&w=500&q=60",
        "https://images.unsplash.com/photo-1517849845537-4d257902454a?auto=format&fit=crop&w=500&q=60",
        "https://images.unsplash.com/photo-1605568420105-beb2ce076ca4?auto=format&fit=crop&w=500&q=60"
    ]
    
    labels = ["Pos (Golden)", "Neg (Golden)", "Neg (Pug)", "Neg (Husky)"]
    
    print("Running inference and extracting embeddings...")
    ref_img, results = pipeline.compare(reference, queries)
    
    print("Generating visualisation...")
    fig, axes = plt.subplots(1, 5, figsize=(20, 4))
    
    axes[0].imshow(ref_img)
    axes[0].set_title("Reference Dog")
    axes[0].axis("off")
    
    for i, (sim, url, img) in enumerate(results):
        original_idx = queries.index(url)
        label = labels[original_idx]
        
        axes[i+1].imshow(img)
        axes[i+1].set_title(f"Rank {i+1}\nSim: {sim:.3f}\n{label}")
        axes[i+1].axis("off")
            
    plt.tight_layout()
    # Save directly in the track1-cv-dogs folder
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluation_results.png")
    plt.savefig(output_path)
    print(f"Success! Saved visualisation to {output_path}")

if __name__ == "__main__":
    evaluate_and_visualise()
