# MALD aerial litter benchmark · anonymous review candidate v1
562 aerial images with 6,114 paired object annotations in five classes. The same image collection supports two independent protocols.

## Images and labels
Extract all six images-NN.zip archives into the repository root. Each archive contributes a disjoint subset to images/. Match the filename stem to image_id in image_splits.csv and the top-level key in annotations.json. Images use original dimensions and decoded RGB values. Object IDs start at 1 within each image. HBB has two opposite corners, OBB has four consecutive vertices. Coordinates are absolute pixels from the top left. An empty array denotes a labeled image with no objects. Class IDs 0–4 are bottle, cup, paper, other_waste, bag. Paper cups follow the paper class.

## Protocols
SS-01/02/03 = same-site training/validation/test. CH-01/02/03 = height protocol training/validation/test. Use one protocol at a time. Split originals before tiling. The training data cover sites represented in the SS test set. CH reserves low-altitude reference images for testing, selects models on held-out 20 m images and includes all 30 m images in the test set. Capture group definitions are protocol-specific. Height is relative to takeoff where recorded. height_evidence distinguishes direct DJI readings, ground-registration inference, time-bracket inference and object-size proxies. Filter by evidence for sensitivity analyses.

## Object size and evaluation
objects.csv records original annotation area (pixel²), its square root (pixels), and size group for each task. HBB boundaries are 32 and 56, OBB boundaries are 24 and 40. Both endpoints belong to medium. All views of the same original inherit its split. Run python rebuild_tables.py to reproduce A1–A3. For the benchmark, map tile predictions to original coordinates and merge duplicate same-class boxes before scoring. See evaluate.py --help for scoring stitched predictions. Dataset checksum files identify the exact release candidates.

## Distribution status
Local anonymous-review candidate. Data distribution and reuse terms require rights-holder approval before public release. The release contains site and acquisition-group codes and nominal heights for replication.
