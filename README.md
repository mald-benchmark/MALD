# MALD | Multi-Altitude Aerial Litter Dataset

MALD contains 562 full-resolution images, 6,114 paired annotations, 15 sites, 198 still photographs and 364 frames from 30 videos. Each occurrence in an image is counted separately. The benchmark covers known sites (SS), altitude transfer (CH) and held-out sites (CS-5). The three protocols reuse the same images and must be evaluated separately.

## Files and identifiers

- image_splits.csv records anonymous image IDs, site codes, capture groups, width, height, nominal altitude, evidence, anonymized image hashes and SS/CH assignments.
- cs5_splits.csv gives five assignments per original, keyed by image_id. Each fold uses nine sites for training, three for validation and three for testing. Each image is tested once.
- annotations.json is keyed by image_id. Each object has an object_id unique within its image. An empty list is a labeled background image. Coordinates are absolute pixels from the top left. HBB uses two opposite corners, OBB uses four consecutive vertices.
- Class IDs from 0 through 4 denote bottle, cup, paper, other_waste and bag, respectively. Paper cups belong to paper.
- objects.csv gives original-image areas, square-root scales and size bins. HBB area is width times height. OBB area uses the shoelace formula on the four vertices. The boundaries are 32 and 56 pixels for HBB, 24 and 40 pixels for OBB. Both limits are included in the medium group. Never reassign size from a tile or detection.
- image_volumes.csv indexes the six separate image volumes. IMAGE_SHA256SUMS.txt covers these archives. The metadata package does not contain photographs. If authorized image volumes are available, extract all six in the same directory to populate images/.

## Evaluation

Use Python 3.10 or later. Run these commands from the metadata directory.

~~~sh
python -m pip install -r requirements.txt
python rebuild_tables.py
python evaluate.py predictions.json --split SS-03 --task obb
python evaluate.py predictions.json --split CH-03 --task hbb
python evaluate.py predictions.json --split CS5-F1-test --task hbb
~~~

Each example needs its own predictions. Supply every assigned image ID, including empty arrays when the detector reported no boxes. Each array item has integer class_id, numeric score, and points (four ordered corner pairs in original pixels, optionally repeating the first point at the end). Example of the record format for one image:

~~~json
{"MALD0001": [{"class_id": 0, "score": 0.8, "points": [[1,2],[1,8],[9,8],[9,2]]}]}
~~~

Split before tiling. Use 1024-pixel windows, stride 820 and edge alignment, keeping empty tiles and annotations with at least 10% visible area. Add the tile offsets and perform class-wise suppression at IoU 0.50 before running the evaluator. Submit candidates down to confidence 0.001. Preserve prediction order for equal scores.

SS-01/02/03 and CH-01/02/03 denote training/validation/test. SS separates still photographs and whole videos. CH trains on 5/10/15 m images and validates at 20 m. All five heights appear in the test set. CS5-F1-test through CS5-F5-test are evaluated independently. Use -val instead of -test to score validation images. Select checkpoints on validation only. The published CS-5 configuration uses YOLO11s-HBB with seed 42, AdamW, lr0 0.001111, batch 16, 8 workers and 100 epochs per fold. Select the highest whole-image validation mAP50:95.

Outputs are fractions. AP uses class-specific one-to-one matching and a 101-point precision envelope at ten IoUs from 0.50 through 0.95. Report AP50, AP75 and AP50:95. Fixed counts use confidence >= 0.25 and IoU >= 0.50. The micro section uses pooled counts. The confusion matrix permits cross-class matches and uses predictions as rows, ground truth as columns, with background last. Transpose to display ground truth as rows.

A1 to A3 summarize SS and CH. A4 covers all 15 CS-5 partitions. reference_yolo11s_hbb.csv gives whole-image reference scores. CH-03 is YOLO11s-HBB. Average the five fold AP values equally. Report pooled object recall separately.

## Height evidence and release status

The bins represent nominal heights, with boundaries 7.5, 12.5, 17.5 and 25 m. The higher bin includes its lower boundary. DJI XMP denotes relative height above takeoff, not terrain clearance. For frames, the assignment sources are ground registration (215), time brackets (10) or object-size proxies (139). Use only DJI XMP for the direct-record sensitivity analysis. Interpret altitude comparisons in light of site composition and size-group changes.

Anonymous review materials. Image access and redistribution terms are separate from these evaluation files.
