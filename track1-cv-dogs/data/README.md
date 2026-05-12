# Data Directory

Place your dataset here, organised with **one sub-folder per individual dog**.

## Expected Layout

```
data/
└── dogs/
    ├── dog_001/
    │   ├── img_001.jpg   ← used as reference (first image alphabetically)
    │   ├── img_002.jpg   ← queries
    │   └── img_003.jpg
    ├── dog_002/
    │   ├── img_001.jpg
    │   └── img_002.jpg
    └── ...
```

The **first image** (alphabetically) in each folder is treated as the reference.
All remaining images in the same folder are positive queries (same dog).
Images from other folders are used as negatives.

## Recommended Dataset: Stanford Dogs

1. Download from http://vision.stanford.edu/aditya86/ImageNetDogs/
2. Unzip — you'll get `Images/` with breed folders containing individual images.
3. For Re-ID evaluation, pick a subset of breeds and reorganise by individual:
   - Each image filename often encodes the individual ID — check the annotation files.
   - Alternatively, manually select ~5 images of the same individual dog per folder.

## Minimal Sample (for quick testing)

You can test with just 2–3 dogs, 2+ images each:

```
data/
└── dogs/
    ├── labrador_001/
    │   ├── ref.jpg
    │   └── query.jpg
    └── labrador_002/
        ├── ref.jpg
        └── query.jpg
```

## Supported Formats

`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`
