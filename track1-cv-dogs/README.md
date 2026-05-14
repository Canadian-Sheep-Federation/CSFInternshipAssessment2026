# Dog Re-Identification Pipeline

A pipeline for re-identifying individual dogs across images using DINOv2 embeddings and cosine similarity.

---

## Setup

**Requirements:** Python 3.12+

1. Create and activate a virtual environment:

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

2. Install PyTorch (CPU):

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

3. Install remaining dependencies:

```bash
pip install -r requirements.txt
```

---

## Dataset

Organise your images in the following structure — one folder per dog identity:

```
data/dogs/
├── dog_name_1/
│   ├── img_01.jpg
│   ├── img_02.jpg
│   └── ...
├── dog_name_2/
│   └── ...
```

Each identity folder needs at least 2 images. The folder name is used as the identity label.

---

## Usage

### 1. Run the pipeline (reference vs query directory)

Given a reference image, rank all query images by similarity:

```bash
python pipeline.py --reference data/dogs/jiffpom/img_01.jpg \
                   --query_dir data/dogs/ \
                   --top_k 5
```

| Argument | Description | Default |
|---|---|---|
| `--reference` | Path to the reference image | required |
| `--query_dir` | Directory of query images to rank | required |
| `--top_k` | Number of top matches to display | 10 |

---

### 2. Evaluate (Rank-1, mAP, precision/recall)

Run leave-one-out evaluation across all identities in the dataset:

```bash
python evaluate.py --data_dir data/dogs/
```

| Argument | Description | Default |
|---|---|---|
| `--data_dir` | Dataset directory | `data/dogs` |
| `--threshold` | Similarity threshold for precision/recall and open-set rejection | 0.7 |

Outputs Rank-1 accuracy, mAP, precision/recall at threshold, and open-set rejection rate.

---

### 3. Visualise results

Generate per-query result images and a summary chart:

```bash
python visualise.py --data_dir data/dogs/ --n_queries 7 --top_k 5
```

To also generate open-set rejection visualisations, pass `--open_set` with identity names to treat as unknown:

```bash
python visualise.py --data_dir data/dogs/ --n_queries 7 \
                    --open_set loki alvannee
```

| Argument | Description | Default |
|---|---|---|
| `--data_dir` | Dataset directory | `data/dogs` |
| `--n_queries` | Number of query examples to visualise | 5 |
| `--top_k` | Top-k matches to show per query | 5 |
| `--output_dir` | Where to save output images | `results/` |
| `--open_set` | Identity names to treat as unknown | None |
| `--threshold` | Rejection threshold for open-set visualisation | 0.7 |

All output images are saved to `results/`.

---

## Results

Evaluated on 7 dog identities, 8 images each (56 total):

| Metric | Value |
|---|---|
| Rank-1 Accuracy | 98.2% |
| mAP | 95.4% |
| Precision @ 0.7 | 100% |
| Recall @ 0.7 | 42.3% |
| Open-set rejection rate | 100% (16/16) |

See [REPORT.md](REPORT.md) for full analysis including failure modes and design decisions.
