# Vision QC inspection summary

- Images inspected: **12**
- Passed: **2**
- Failed: **10**

## Defect counts

- `dent_blob`: 2
- `edge_damage`: 2
- `extra_hole`: 2
- `missing_hole`: 2
- `scratch`: 2

## Per-image results

| File | Status | Defects | Matched holes | Part size (px) |
| --- | --- | --- | ---: | ---: |
| `clean_01.pgm` | pass | - | 4 | 120 x 70 |
| `clean_02.pgm` | pass | - | 4 | 120 x 70 |
| `dent_blob_01.pgm` | fail | dent_blob | 4 | 120 x 70 |
| `dent_blob_02.pgm` | fail | dent_blob | 4 | 120 x 70 |
| `edge_damage_01.pgm` | fail | edge_damage | 4 | 120 x 70 |
| `edge_damage_02.pgm` | fail | edge_damage | 4 | 120 x 70 |
| `extra_hole_01.pgm` | fail | extra_hole | 4 | 120 x 70 |
| `extra_hole_02.pgm` | fail | extra_hole | 4 | 120 x 70 |
| `missing_hole_01.pgm` | fail | missing_hole | 3 | 120 x 70 |
| `missing_hole_02.pgm` | fail | missing_hole | 3 | 120 x 70 |
| `scratch_01.pgm` | fail | scratch | 4 | 120 x 70 |
| `scratch_02.pgm` | fail | scratch | 4 | 120 x 70 |

> These results are from synthetic sample images. They show that the
> pipeline runs end to end; they are not a claim of factory accuracy.
