# Vision QC Inspector

A small computer-vision project for inspecting a sheet-metal part from a grayscale image.

I built this as a Robotics & AI student project after seeing how much manual checking still happens in manufacturing. The idea is simple: take an image of a plate, find the part, check the drilled holes, look for surface defects or edge damage, and produce a pass/fail report.

Right now it works on synthetic images that I generate in the project. It is **not** tested on a real factory camera, and I am not claiming factory-level accuracy. The useful part is the full pipeline: image loading, thresholding, connected components, measurements, inspection rules, batch processing, and reports.

## What it checks

The sample part is a rectangular plate with four holes. The inspector checks for:

- clean parts
- scratches
- dent/blob-like dark regions
- missing holes
- extra holes
- edge damage
- basic part-size mismatch

The core uses only the Python standard library. I did not use OpenCV in this version because I wanted the image-processing steps to stay visible and easy to explain. The code is split so an OpenCV camera adapter can be added later: convert a camera frame to grayscale rows, wrap it in `GrayImage`, and call the same inspector.

## How it works

1. Load an ASCII PGM (`P2`) image.
2. Threshold the image to separate the bright plate from the dark background.
3. Find connected components in the bright and dark masks.
4. Use the largest bright component as the plate and measure its bounding box.
5. Look at dark components inside the plate.
6. Match round components to the four expected hole positions.
7. Classify unmatched dark regions by size and shape. For example, a scratch is long and thin, while a dent/blob is larger and fills more of its bounding box.
8. Estimate edge damage from missing plate area. This was needed because a notch in the edge joins the background, so it does not appear as a separate dark component.
9. Write CSV, JSON, Markdown, and SVG reports for a batch.

## Project structure

```text
vision-qc-inspector/
├── run_demo.py
├── samples/                 # generated PGM images + manifest.csv
├── reports/                 # sample output from the demo run
├── docs/
│   └── design-notes.md
├── src/
│   └── vision_qc/
│       ├── image.py         # GrayImage + PGM loading/saving
│       ├── synthetic.py     # sample part generator
│       ├── processing.py    # thresholding + connected components
│       ├── inspector.py     # inspection rules
│       ├── report.py        # CSV/JSON/Markdown/SVG reports
│       └── cli.py           # command-line interface
└── tests/
```

## Run it

You need Python 3.10 or newer. There are no packages to install for the core project.

Generate the sample images, inspect them, and create reports:

```bash
python3 run_demo.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

Inspect one image:

```bash
PYTHONPATH=src python3 -m vision_qc inspect samples/clean_01.pgm
PYTHONPATH=src python3 -m vision_qc inspect samples/scratch_01.pgm --json
```

Generate a fresh sample set:

```bash
PYTHONPATH=src python3 -m vision_qc generate --output samples --count-per-type 2 --seed 42
```

Inspect a folder and write reports somewhere else:

```bash
PYTHONPATH=src python3 -m vision_qc batch samples --output reports
```

Note: `inspect` exits with code `0` for a pass and `1` for a fail, which is useful if this is later connected to a script or PLC-style workflow.

## Sample run

The included demo generated 12 images: two clean parts and two of each defect type.

| Result | Count |
| --- | ---: |
| Passed | 2 |
| Failed | 10 |
| `scratch` | 2 |
| `dent_blob` | 2 |
| `missing_hole` | 2 |
| `extra_hole` | 2 |
| `edge_damage` | 2 |

The full output is in [`reports/summary.md`](reports/summary.md), with machine-readable results in [`reports/inspection_results.csv`](reports/inspection_results.csv) and [`reports/inspection_results.json`](reports/inspection_results.json). There is also a simple chart in [`reports/summary.svg`](reports/summary.svg).

This only proves the pipeline works on my synthetic data. Real parts will have reflections, shadows, oil marks, camera blur, and positioning error, so the thresholds would need proper tuning.

## Why PGM?

I used ASCII PGM because the sample images stay as text files. That makes the repository easy to inspect and avoids committing binary images while the generator is still changing. It is not a format I would use for a real camera system.

## Limitations

- The part is expected to be roughly centred and axis-aligned.
- The background and plate need enough brightness contrast for thresholding.
- Hole positions are configured for one part design.
- A scratch touching a hole may merge with the hole component and be classified incorrectly.
- Very small defects below the minimum component area are ignored.
- Lighting changes, shadows, and reflective metal are not handled properly yet.
- There is no camera capture code in this version.

## Next steps

- Add an OpenCV adapter for webcam or USB camera frames.
- Add part alignment using contour corners before checking hole positions.
- Test with photos of real sheet-metal pieces under different lighting.
- Save annotated images showing the plate outline, holes, and defect boxes.
- Compare the rule-based approach with a small YOLO or classical ML classifier once I have labelled real images.
- Add a simple live dashboard for pass/fail counts during a batch run.

## License

MIT. See [`LICENSE`](LICENSE).
