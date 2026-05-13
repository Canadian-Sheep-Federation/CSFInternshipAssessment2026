"""Frozen DINOv2 (timm) backbone: PIL images -> L2-normalised embeddings.

No fine-tuning; see README / REPORT for rationale.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image
from torch import Tensor


def resolve_device(name: str = "auto") -> torch.device:
    """Pick a torch device. ``auto`` prefers MPS > CUDA > CPU."""
    if name != "auto":
        return torch.device(name)
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class Embedder:
    """Produces L2-normalised embeddings from PIL images.

    The image transform is taken directly from the model's pretraining
    config (via timm) so we don't accidentally drift from the
    normalisation the backbone was trained with -- doing so silently
    degrades feature quality with no error message.
    """

    def __init__(
        self,
        model_name: str = "vit_small_patch14_dinov2.lvd142m",
        image_size: int | None = 224,
        device: str = "auto",
    ) -> None:
        self.device = resolve_device(device)
        # num_classes=0 strips the classification head and gives us the
        # pooled feature vector (CLS token for ViTs).
        # Passing img_size triggers timm to interpolate the pretrained
        # positional embeddings to our chosen resolution -- DINOv2 was
        # pretrained at 518, but 224 is ~5x faster on CPU/MPS with only
        # a small accuracy hit on ReID-style tasks.
        create_kw: dict = {"pretrained": True, "num_classes": 0}
        if image_size is not None:
            create_kw["img_size"] = image_size
        self.model = timm.create_model(model_name, **create_kw)
        self.model.eval().to(self.device)

        data_cfg = timm.data.resolve_model_data_config(self.model)
        if image_size is not None:
            data_cfg["input_size"] = (3, image_size, image_size)
        self.transform = timm.data.create_transform(**data_cfg, is_training=False)
        self.dim: int = int(self.model.num_features)

    @torch.inference_mode()
    def embed_images(self, images: Sequence[Image.Image], batch_size: int = 32) -> np.ndarray:
        """Embed a sequence of PIL images. Returns an (N, dim) numpy array.

        Output rows are L2-normalised so cosine similarity is just a dot
        product downstream.
        """
        if not images:
            return np.zeros((0, self.dim), dtype=np.float32)

        out_chunks: list[Tensor] = []
        for start in range(0, len(images), batch_size):
            batch_imgs = images[start : start + batch_size]
            batch_tensor = torch.stack([self.transform(im.convert("RGB")) for im in batch_imgs]).to(self.device)
            features = self.model(batch_tensor)
            features = torch.nn.functional.normalize(features, dim=1)
            out_chunks.append(features.cpu())

        return torch.cat(out_chunks, dim=0).numpy().astype(np.float32)

    def embed_paths(self, paths: Iterable[Path], batch_size: int = 32) -> np.ndarray:
        """Convenience: load images from disk and embed them."""
        # Materialise the iterable so we can pass it to embed_images.
        path_list = list(paths)
        images = [Image.open(p) for p in path_list]
        try:
            return self.embed_images(images, batch_size=batch_size)
        finally:
            for im in images:
                im.close()


def load_cached_embeddings(path: Path) -> tuple[np.ndarray, list[str], list[str]]:
    """Load a split .npz produced by ``embed_dataset.py`` (embeddings, dog_ids, paths)."""
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run 2-evaluation/scripts/embed_dataset.py first.")
    data = np.load(path, allow_pickle=False)
    return data["embeddings"], list(data["dog_ids"]), list(data["paths"])


def load_cached_embeddings_or_exit(path: Path) -> tuple[np.ndarray, list[str], list[str]]:
    """Like :func:`load_cached_embeddings` but ``sys.exit`` on missing file (CLI scripts)."""
    try:
        return load_cached_embeddings(path)
    except FileNotFoundError as e:
        sys.exit(str(e))
