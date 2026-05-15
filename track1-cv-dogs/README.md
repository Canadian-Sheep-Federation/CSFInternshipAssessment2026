# Dog Re-Identification Pipeline

A prototype Computer Vision pipeline designed to identify if a query image contains the same individual dog as a reference image.

## Setup Instructions

1. Ensure you have Python 3.8+ installed.
2. Navigate to the `track1-cv-dogs` directory.
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

To run the evaluation pipeline:
```bash
python pipeline.py
```

### What happens when you run it?
1. The script automatically downloads a small curated prototype dataset of dog images using `requests` and `Pillow`.
2. It loads a pre-trained `ResNet50` feature extractor from PyTorch.
3. It computes the 2048-dimensional feature embeddings for the reference dog and all query dogs.
4. It compares them using Cosine Similarity and ranks the query images from most similar to least similar.
5. Finally, it uses `matplotlib` to generate a visual evaluation plot showing the reference, the ranked queries, their similarity scores, and ground truth labels. This plot is saved locally as `evaluation_results.png`.

Read `REPORT.md` for a full breakdown of the architectural decisions, failure modes, and what it would take to adapt this pipeline for sheep.
