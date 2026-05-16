# Dog Re-Identification Pipeline

A computer vision pipeline that identifies whether query images contain the same individual dog as a reference image, using CLIP embeddings and cosine similarity.

---

## How It Works

The pipeline uses OpenAI's CLIP vision model to extract a feature embedding (a list of numbers describing visual appearance) from each image. It then compares query embeddings to the reference using cosine similarity: the higher the score, the more visually similar the dog is to the reference.

---

## Setup

**Requirements:** Python 3.11+

**1. Clone this repository and navigate to the track folder:**

```bash
cd track1-cv-dogs
```

**2. Create a virtual environment:**

```bash
py -3.11 -m venv .venv
```

**3. Activate it:**

- Windows:
```bash
.venv\Scripts\Activate.ps1
```
- Mac/Linux:
```bash
source .venv/bin/activate
```

**4. Install dependencies:**

```bash
pip install -r requirements.txt
```

> Note: PyTorch and the CLIP model will be downloaded automatically on the pilot run.

---

## Usage

```bash
python pipeline.py --reference data/reference --query data/query
```

---

## Data

```
data/
├── reference/
│   ├── dougpug1.jpg      ← reference images of the target dog
│   └── dougpug2.jpg
└── query/
    ├── dougpug3.jpg      ← same dog (should match)
    ├── dougpug4.jpg      ← same dog (should match)
    ├── otherdog1.jpg     ← different dogs here and below (should not match)
    ├── otherdog2.jpg
    ├── otherdog3.jpg
    ├── otherdog4.jpg
    ├── otherdog5.jpg
    └── otherdog6.jpg
```

The reference dog is Doug the Pug, a well-known public figure dog with many clear, publicly available photos. The other query images are sourced from the Stanford Dogs Dataset.

---

## Example Output

```
--- RESULTS (highest = most similar to reference) ---

✅ MATCH    | 0.7939 | dougpug3.jpg
✅ MATCH    | 0.7831 | dougpug4.jpg
❌ NO MATCH | 0.6161 | otherdog4.jpg
❌ NO MATCH | 0.5941 | otherdog2.jpg
❌ NO MATCH | 0.5760 | otherdog5.jpg
❌ NO MATCH | 0.5502 | otherdog6.jpg
❌ NO MATCH | 0.4172 | otherdog1.jpg
❌ NO MATCH | 0.4097 | otherdog3.jpg
```

A visualisation (`results.png`) is also saved to the project folder showing each query image with a green border for matches and red for non-matches.

---

## Dependencies

See `requirements.txt`. Key libraries:

- [PyTorch](https://pytorch.org/)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers)
- [Pillow](https://python-pillow.org/)
- [Matplotlib](https://matplotlib.org/)
