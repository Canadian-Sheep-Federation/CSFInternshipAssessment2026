"""Dataset layout helpers.

The on-disk layout after `prepare_dataset.py` is::

    data/processed/
        gallery/<dog_id>/<image>.jpg     # enrolled reference images
        query/<dog_id>/<image>.jpg       # held-out queries of enrolled dogs
        unknown/<dog_id>/<image>.jpg     # queries of dogs NOT in the gallery

Every <dog_id> is a stable integer string from the DogFaceNet label space.
This module just walks those directories; nothing here is dataset-specific
beyond that convention, which keeps the pipeline reusable on any dataset
that follows the same per-individual subfolder layout.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass(frozen=True)
class ImageRecord:
    """A single image on disk plus its identity label."""

    path: Path
    dog_id: str
    split: str  # "gallery", "query", or "unknown"

    @property
    def is_unknown(self) -> bool:
        return self.split == "unknown"


def iter_split(root: Path, split: str) -> Iterator[ImageRecord]:
    """Yield every image under ``root/split/<dog_id>/<image>``."""
    split_dir = root / split
    if not split_dir.exists():
        return
    for dog_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
        for img_path in sorted(dog_dir.iterdir()):
            if img_path.suffix.lower() in _IMAGE_EXTS:
                yield ImageRecord(path=img_path, dog_id=dog_dir.name, split=split)


def load_split(root: Path, split: str) -> list[ImageRecord]:
    """Eager version of :func:`iter_split` returning a sorted list."""
    return list(iter_split(root, split))
