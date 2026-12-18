# Design notes

These are notes I kept while building the first version. Leaving them here because the choices and mistakes are part of the project.

## Why synthetic images first?

I did not have a fixed camera setup or a labelled set of real defective parts. Synthetic images let me control one defect at a time and know the expected answer. The downside is obvious: the images are much cleaner than a real workshop photo.

## Things that did not work straight away

### Edge damage was invisible to component detection

My first idea was to find dark components inside the plate and classify them. That worked for holes, scratches, and the dent/blob. It failed for edge damage because the notch connects directly to the dark background.

The fix was to calculate how much of the plate bounding box is missing after accounting for the bright plate and the interior dark components. If too much area is unexplained, I report `edge_damage`.

### Scratches and holes can merge

If a scratch touches a drilled hole, connected-component labelling sees one combined shape instead of two features. In the generator I kept the scratch away from the holes for now. A real version would need shape analysis or a model that can separate overlapping features.

### One threshold is fragile

A single threshold at 100 works for the generated images because the background, holes, and plate are far apart in brightness. Real sheet metal reflects light unevenly, so this will be one of the first things to break with camera photos. Adaptive thresholding or better lighting would be needed.

### Hole matching needs alignment

Hole positions are currently measured from the plate bounding box. That is fine when the part is axis-aligned. If the part is rotated, the expected positions will drift. The next sensible step is to detect the plate corners and align the image before inspection.

## Why no OpenCV yet?

I know OpenCV would make camera capture and contour detection easier. I left it out of the core because I wanted to understand thresholding and connected components properly instead of calling a function and moving on.

The structure still leaves room for it:

- `image.py` owns the grayscale image type.
- `processing.py` works on plain masks.
- `inspector.py` receives a `GrayImage`, not a file path or camera object.

An OpenCV adapter only needs to capture a frame, convert it to grayscale, and pass the rows into `GrayImage`.

## What I would test next

1. Photos of a real metal plate on a dark surface.
2. The same plate rotated by 5, 10, and 20 degrees.
3. Different lighting from one side.
4. Marker scratches of different widths.
5. Holes partly covered by shadow.

I expect the current rules to fail on some of those. That is useful data for deciding whether to improve the classical pipeline or move to a learned detector.
