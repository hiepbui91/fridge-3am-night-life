# One Image: The Fridge at 3 A.M.

A single-frame cartoon for the make.fun bounty
"One Image: The Fridge at 3 A.M." — inside an open fridge at night, the
leftovers hold a secret meeting around a plate-table under the fridge
light: a drumstick, a cheese wedge, a boiled egg chairing the meeting, a
carrot and a pickle. A stern milk-carton guard shines its flashlight on a
guilty slice of cake with a bite already taken out of it and crumbs on
its chin. The little clock on the wall reads 3:00. No captions — the
joke is meant to read at thumbnail size in two seconds.

## How it works

`main.py` uses only the Python standard library. It draws the scene with
hand-written primitives (rectangles, ellipses, polygons, thick lines) on
a 1024×1024 RGB canvas and encodes the PNG itself with `zlib`/`struct`.
The output is fully deterministic.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
# writes /output/entry.png (1024×1024, well under 1 MiB)
```

If `MAKEFUN_OUTPUT_DIR` is not set, it falls back to `/output`.
