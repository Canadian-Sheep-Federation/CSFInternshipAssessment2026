# Dog Re-Identification (ReID) Prototype

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-Active-ee4c2c.svg)](https://pytorch.org/)
[![HuggingFace](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Datasets%20%7C%20Transformers-orange)](https://huggingface.co/)

This repository contains a prototype pipeline for **individual animal re-identification (ReID)**, developed as part of the Canadian Sheep Federation (CSF) AI Programmer Internship assessment (Track 1).

The system is designed to distinguish one specific dog from another (even within the same breed) using fine-grained visual features, effectively answering the question: *"Is this the same dog as in the reference image?"*

## 🧠 Architectural Overview

Given the constraints of time and computational resources, training a custom ResNet or OSNet architecture from scratch was impractical. Instead, this pipeline leverages a **Zero-Shot Instance Retrieval** approach:

1.  **Dataset Handling:** Utilizes `DogFaceNet` (via Hugging Face) to ensure images are grouped by *individuals* (IDs) rather than *breeds* (classes), preventing data leakage and strictly adhering to ReID problem parameters.
2.  **Feature Extractor:** Employs Meta's **DINOv2** (`dinov2-base`). As a state-of-the-art vision transformer self-supervised on diverse datasets, DINOv2 excels at extracting deep semantic and geometric features without requiring domain-specific fine-tuning.
3.  **Similarity Metric:** Uses **Cosine Similarity** with L2-normalized embeddings (768-dimensional vectors) to compare Query images against the Reference gallery.
4.  **Open-Set Verification:** Implements a strict distance threshold to determine if a query matches the target or if it is an unknown/distractor dog.

## 🛠️ Environment & Setup

To ensure a frictionless review process without local dependency hell or "CUDA Out of Memory" errors, the entire pipeline is consolidated into a single Jupyter Notebook optimized for **Google Colab**.

### Prerequisites
- A Google account to access Google Colab.
- **Hardware Assumption:** A standard **T4 GPU** (available for free in Colab) is sufficient since the model is run in `eval()` mode (inference only, no gradient tracking).

### Dependencies
The pipeline relies on the following core libraries (installed automatically in the notebook):
- `torch`, `torchvision` (PyTorch core)
- `transformers` (Hugging Face - DINOv2 model loading)
- `datasets` (Hugging Face - DogFaceNet dataset loading)
- `scikit-learn` (Metrics evaluation)
- `matplotlib` (Visualizations)

## 🚀 How to Run

1. Open the provided notebook (`Dog_ReID_Pipeline.ipynb`) in Google Colab.
2. Navigate to **Runtime > Change runtime type** and ensure the Hardware Accelerator is set to **T4 GPU**.
3. Run all cells sequentially (`Runtime > Run all`).

The script is entirely self-contained. It will automatically:
- Download and structure the DogFaceNet dataset.
- Load the DINOv2 model into VRAM.
- Construct the Reference Gallery and Query test pools.
- Run the evaluation and print performance metrics.
- Generate a `matplotlib` plot visualizing successes, true negatives, and failure modes.

## 📊 Evaluation & Results

The pipeline is evaluated on a random permutation of targets and distractors (Open-Set setting). The evaluation strategy focuses on the metrics suggested in the assessment brief:

* **Threshold-based Verification (Accuracy):** ~90% - 100%. By implementing a strict distance threshold (e.g., 0.75 - 0.85), the system successfully performs Open-Set recognition, correctly identifying the target dog while rejecting unknown distractors.
* **Mean Average Precision (mAP):** ~98% - 100%. This metric evaluates the ranking quality. It demonstrates DINOv2's exceptional ability to rank true positive matches higher than impostors, regardless of the rigid threshold cut-off.

For a deep dive into the methodology, observed failure modes (e.g., threshold sensitivity, pose variation), and notes on how this system would generalize to other species like sheep, please read the [REPORT.md](./REPORT.md).